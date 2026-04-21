from __future__ import annotations

from functools import lru_cache

import streamlit as st
from supabase import Client, create_client


@lru_cache(maxsize=1)
def _client() -> Client:
    return create_client(
        st.secrets["supabase"]["url"],
        st.secrets["supabase"]["key"],
    )


def load_ratings(user_id: str) -> dict[int, int]:
    resp = (
        _client()
        .table("ratings")
        .select("film_id,score")
        .eq("user_id", user_id)
        .execute()
    )
    return {row["film_id"]: row["score"] for row in resp.data}


def save_rating(user_id: str, film_id: int, score: int) -> None:
    _client().table("ratings").upsert(
        {"user_id": user_id, "film_id": film_id, "score": score},
        on_conflict="user_id,film_id",
    ).execute()
