from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.exceptions import HTTPException
from sqlmodel import select

from app.dependencies import SessionDep, permission_required
from app.models.auth import User
from app.models.books import Book, BookCreate, BookPublic, BookUpdate


router = APIRouter(
    prefix="/books",
    tags=['books']
)


@router.get("/", response_model=list[BookPublic])
async def books_list(
    current_user: Annotated[User, Depends(permission_required("book.read"))],
    session: SessionDep,
    title: str | None = None,
    author: str | None = None,
    limit: int = 100,
    offset: int = 0
):
    statement = select(Book)

    if title:
        statement = statement.where(Book.title.contains(title))
    
    if author:
        statement = statement.where(Book.author.contains(author))
    
    statement = statement.offset(offset).limit(limit)
    return session.exec(statement)


@router.get("/{book_id}/", response_model=BookPublic)
async def book_detail(book_id: int, session: SessionDep):
    book: Book | None = session.get(Book, book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="book not found"
        )
    return book


@router.post("/", response_model=BookPublic, status_code=status.HTTP_201_CREATED)
async def book_create(
    book: BookCreate, 
    session: SessionDep,
    current_user: Annotated[User, Depends(permission_required("book.create"))]
):
    new_book = Book.model_validate(book)
    new_book.owner_id = current_user.id
    session.add(new_book)
    session.commit()
    session.refresh(new_book)

    return new_book


@router.put("/{book_id}/", response_model=BookPublic, status_code=status.HTTP_200_OK)
async def book_update(
    book_id: int,
    book: BookUpdate,
    session: SessionDep,
    current_user: Annotated[User, Depends(permission_required("book.update"))]
):
    book_exists = session.get(Book, book_id)

    if not book_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="book not found"
        )
    
    if book_exists.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User not allowed"
        )

    book_db = book.model_dump(exclude_unset=True)
    book_exists.sqlmodel_update(book_db)
    session.add(book_exists)
    session.commit()
    session.refresh(book_exists)

    return book_exists


@router.delete("/{book_id}/", status_code=status.HTTP_204_NO_CONTENT)
async def book_delete(
    book_id: int, 
    session: SessionDep,
    current_user: Annotated[User, Depends(permission_required("book.delete"))]
):
    book: Book | None = session.get(Book, book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="book not found"
        )
    
    if book.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User not allowed"
        )
    
    session.delete(book)
    session.commit()
