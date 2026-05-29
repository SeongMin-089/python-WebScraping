from odmantic import Model


class CafeArticleModel(Model):
    keyword: str
    title: str
    description: str
    cafename: str
    cafeurl: str
    link: str
    is_favorite: bool = False

    model_config = {"collection": "cafe_articles"}