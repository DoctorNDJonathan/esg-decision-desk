"""Shared classroom state: classes, students' progress and instructor shocks.

Held in the app's shared memory (st.cache_resource), which every visitor's session sees.
It is not a database: everything resets when Streamlit Community Cloud restarts or sleeps the app.
"""
import secrets
import threading
import time

import streamlit as st

import config as C
from engine import shocks as SH

MAX_CLASSES = 100
MAX_STUDENTS = 300
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O or 1/I


@st.cache_resource
def _store():
    return {"lock": threading.Lock(), "classes": {}}


def instructor_code():
    """Set INSTRUCTOR_CODE in the app's Streamlit secrets; the repo default is public."""
    try:
        return str(st.secrets.get("INSTRUCTOR_CODE", C.INSTRUCTOR_CODE))
    except Exception:          # no secrets file at all
        return C.INSTRUCTOR_CODE


def create_class(title):
    s = _store()
    with s["lock"]:
        classes = s["classes"]
        if len(classes) >= MAX_CLASSES:
            del classes[min(classes, key=lambda c: classes[c]["created"])]
        code = "".join(secrets.choice(ALPHABET) for _ in range(6))
        while code in classes:
            code = "".join(secrets.choice(ALPHABET) for _ in range(6))
        classes[code] = {"title": title.strip() or "Class", "created": time.time(), "shocks": [],
                         "students": {}, "next_id": 1}
    return code


def get(code):
    return _store()["classes"].get((code or "").strip().upper())


def classes():
    return {c: v["title"] for c, v in sorted(_store()["classes"].items(), key=lambda kv: -kv[1]["created"])}


def join(code, name):
    """Returns the cleaned class code, or raises ValueError with a message for the student."""
    code, name = (code or "").strip().upper(), (name or "").strip()
    cl = get(code)
    if cl is None:
        raise ValueError("No class with that code is running. Check the code with your instructor.")
    if not name:
        raise ValueError("Enter your name or team name.")
    with _store()["lock"]:
        if name not in cl["students"] and len(cl["students"]) >= MAX_STUDENTS:
            raise ValueError("This class is full.")
        cl["students"].setdefault(name, {"round": 0, "joined": time.time()})
        cl["students"][name]["seen"] = time.time()
    return code


def report(code, name, **progress):
    cl = get(code)
    if cl is None or name not in cl["students"]:
        return
    with _store()["lock"]:
        cl["students"][name].update(progress, seen=time.time())


def add_shock(code, shock):
    cl = get(code)
    SH.validate(shock)
    with _store()["lock"]:
        cl["shocks"].append({**shock, "id": cl["next_id"], "at": time.time()})
        cl["next_id"] += 1


def withdraw_shock(code, shock_id):
    cl = get(code)
    with _store()["lock"]:
        cl["shocks"] = [s for s in cl["shocks"] if s["id"] != shock_id]


def shocks(code):
    """Announced shocks, oldest first, as plain shock dicts (with id and time)."""
    cl = get(code)
    return [dict(s) for s in cl["shocks"]] if cl else []


def strip(shock_list):
    return [{k: v for k, v in s.items() if k not in ("id", "at")} for s in shock_list]
