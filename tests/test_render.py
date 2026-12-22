import asyncio

from jeff import render


def test_names_are_escaped():
    html = render.templates.get_template("leaderboard.html").render(standings=[("<b>x</b>", None)])
    assert "&lt;b&gt;x&lt;/b&gt;" in html


def test_failed_render_returns_none(monkeypatch):
    async def broken(html):
        raise RuntimeError

    monkeypatch.setattr(render, "screenshot", broken)
    assert asyncio.run(render.render_card("leaderboard.html", "", standings=[])) is None
