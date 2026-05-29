import re
from html import unescape
from pathlib import Path

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from app.models import mongodb
from app.models.cafe import CafeArticleModel
from app.cafe_scraper import NaverCafeScraper


app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


def clean_text(text: str) -> str:
    text = unescape(text)
    text = re.sub(r"</?b>", "", text)
    return text.strip()


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "카페북북",
            "articles": [],
            "next_url": "/",
        },
    )


@app.get("/search", response_class=HTMLResponse)
async def search(request: Request, q: str):
    keyword = q

    naver_cafe_scraper = NaverCafeScraper()
    articles = await naver_cafe_scraper.search(keyword, 10)

    favorite_articles = await mongodb.engine.find(
        CafeArticleModel,
        CafeArticleModel.is_favorite == True,
    )

    favorite_links = [article.link for article in favorite_articles]

    article_models = []

    for article in articles:
        article_model = CafeArticleModel(
            keyword=keyword,
            title=clean_text(article.get("title", "")),
            description=clean_text(article.get("description", "")),
            cafename=clean_text(article.get("cafename", "")),
            cafeurl=article.get("cafeurl", ""),
            link=article.get("link", ""),
        )

        if article_model.link in favorite_links:
            article_model.is_favorite = True

        article_models.append(article_model)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "카페북북",
            "keyword": q,
            "articles": article_models,
            "next_url": f"/search?q={q}",
        },
    )


@app.post("/favorites")
async def toggle_favorite(
    request: Request,
    keyword: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    cafename: str = Form(...),
    cafeurl: str = Form(...),
    link: str = Form(...),
    next_url: str = Form("/"),
):
    favorite_article = await mongodb.engine.find_one(
        CafeArticleModel,
        (CafeArticleModel.link == link)
        & (CafeArticleModel.is_favorite == True),
    )

    if favorite_article:
        await mongodb.engine.delete(favorite_article)
    else:
        article = CafeArticleModel(
            keyword=keyword,
            title=title,
            description=description,
            cafename=cafename,
            cafeurl=cafeurl,
            link=link,
            is_favorite=True,
        )
        await mongodb.engine.save(article)

    return RedirectResponse(url=next_url, status_code=303)


@app.get("/favorites", response_class=HTMLResponse)
async def favorites(request: Request):
    articles = await mongodb.engine.find(
        CafeArticleModel,
        CafeArticleModel.is_favorite == True,
    )

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "즐겨찾기 목록",
            "articles": articles,
            "next_url": "/favorites",
        },
    )


@app.on_event("startup")
async def on_app_start():
    print("hello server")
    mongodb.connect()


@app.on_event("shutdown")
async def on_app_shutdown():
    print("goodbye server")
    mongodb.close()