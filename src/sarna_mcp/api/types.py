"""Pydantic response models for MediaWiki API results."""

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    title: str
    pageid: int = 0
    snippet: str = ""
    size: int = 0
    wordcount: int = 0
    ns: int = 0


class SearchResponse(BaseModel):
    results: list[SearchResult] = Field(default_factory=list)
    total_hits: int = 0
    query: str = ""


class PageSection(BaseModel):
    index: str
    level: int
    line: str
    anchor: str = ""


class PageCategory(BaseModel):
    ns: int = 14
    title: str


class PageContent(BaseModel):
    title: str
    pageid: int = 0
    html: str = ""
    categories: list[PageCategory] = Field(default_factory=list)


class CategoryMember(BaseModel):
    title: str
    ns: int = 0
    pageid: int = 0


class CategoryResult(BaseModel):
    members: list[CategoryMember] = Field(default_factory=list)
    continue_from: str | None = None


class ArticleData(BaseModel):
    """Wikitext + categories fetched in a single parse API call."""

    title: str
    wikitext: str = ""
    categories: list[PageCategory] = Field(default_factory=list)
