from datetime import date
from sqlmodel import SQLModel, Field

class BookBase(SQLModel):
    title: str = Field(index=True)
    owner_id: int | None = Field(default=None, foreign_key='user.id')
    author: str = Field(index=True)
    published_date: date | None = None
    isbn: int | None = None
    pages: int | None = None



class Book(BookBase, table=True):
    id: int = Field(default=None, primary_key=True)


class BookPublic(BookBase):
    id: int 


class BookCreate(SQLModel):
    title: str = Field(index=True)
    author: str = Field(index=True)
    published_date: date | None = None
    isbn: int | None = None
    pages: int | None = None


class BookUpdate(BookBase):
    title: str | None = None
    author: str | None = None
    published_date: date | None = None
    isbn: int | None = None
    pages: int | None = None


    