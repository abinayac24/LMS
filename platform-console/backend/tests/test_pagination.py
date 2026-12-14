from fastapi.testclient import TestClient

from app.core.pagination import PageParams


def test_page_meta_math() -> None:
    params = PageParams(page=2, page_size=20)
    assert params.offset == 20
    assert params.meta(45) == {"page": 2, "page_size": 20, "total": 45, "total_pages": 3}
    assert params.meta(0)["total_pages"] == 0


def test_defaults_and_meta_in_response(client: TestClient) -> None:
    body = client.get("/_test/items").json()
    assert body["meta"]["page"] == 1
    assert body["meta"]["page_size"] == 20
    assert body["meta"]["total"] == 45
    assert body["meta"]["total_pages"] == 3
    assert body["data"]["sort"] == ["name", "asc"]


def test_sort_and_filter_allowed(client: TestClient) -> None:
    body = client.get(
        "/_test/items?sort_by=created_at&sort_order=desc&status=ACTIVE&page=2&page_size=10"
    ).json()
    assert body["data"] == {"sort": ["created_at", "desc"], "filters": {"status": "ACTIVE"}}
    assert body["meta"]["page"] == 2
    assert body["meta"]["total_pages"] == 5


def test_rejects_non_allow_listed_sort_field(client: TestClient) -> None:
    response = client.get("/_test/items?sort_by=password_hash; DROP TABLE users")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_SORT_FIELD"


def test_rejects_bad_sort_order(client: TestClient) -> None:
    response = client.get("/_test/items?sort_order=sideways")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_SORT_ORDER"


def test_rejects_invalid_page_values(client: TestClient) -> None:
    assert client.get("/_test/items?page=0").status_code == 422
    assert client.get("/_test/items?page_size=0").status_code == 422
    over = client.get("/_test/items?page_size=101")
    assert over.status_code == 422
    assert over.json()["error"]["code"] == "VALIDATION_ERROR"
