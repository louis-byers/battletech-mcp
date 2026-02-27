"""Pydantic response models for MediaWiki API results."""

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    title: str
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


class CategoryMember(BaseModel):
    title: str
    ns: int = 0
    pageid: int = 0
