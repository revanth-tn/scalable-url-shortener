from app.flush_worker import flush_once


def new_link(client, url="https://www.python.org"):
    return client.post("/shorten", json={"url": url})


def test_shorten_creates_a_code(client):
    response = new_link(client)
    assert response.status_code == 201
    assert len(response.json()["code"]) == 7


def test_redirect_is_302_to_the_long_url(client):
    code = new_link(client).json()["code"]
    response = client.get(f"/{code}", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"] == "https://www.python.org/"


def test_unknown_code_is_404(client):
    assert client.get("/doesnotexist", follow_redirects=False).status_code == 404


def test_invalid_url_is_rejected(client):
    assert new_link(client, url="not-a-url").status_code == 422


def test_every_click_is_counted_and_flushed(client):
    code = new_link(client).json()["code"]
    for _ in range(3):
        client.get(f"/{code}", follow_redirects=False)
    assert client.get(f"/stats/{code}").json()["clicks"] == 3   # counted in Redis

    flush_once()                                                 # move to Postgres
    assert client.get(f"/stats/{code}").json()["clicks"] == 3   # still 3, now in Postgres
