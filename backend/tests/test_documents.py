"""
API TESTS for project document links (SOP, SOW, Other).
    list   -> any project member      (PBAC document:view)
    add    -> project owner only      (PBAC document:manage), https links only
    delete -> project owner only, the link must belong to that project

Story:
  owner     created project "Website"
  member    is a member
  outsider  is NOT a member
"""

import pytest

DRIVE_LINK = "https://drive.google.com/file/d/abc123/view"


@pytest.fixture
def people(create_user):
    return {
        "owner": create_user(name="Owner", email="owner@test.com"),
        "member": create_user(name="Member", email="member@test.com"),
        "outsider": create_user(name="Outsider", email="outsider@test.com"),
    }


def h(people, who):
    return people[who][1]


@pytest.fixture
def project_id(client, people):
    pid = client.post("/api/projects", json={"name": "Website"}, headers=h(people, "owner")).json()["data"]["id"]
    client.post(f"/api/projects/{pid}/members", json={"email": "member@test.com"}, headers=h(people, "owner"))
    return pid


def docs_url(project_id: int) -> str:
    return f"/api/projects/{project_id}/documents"


@pytest.fixture
def sow(client, people, project_id):
    """A SOW link added by the owner."""
    response = client.post(
        docs_url(project_id),
        json={"title": "Website SOW", "url": DRIVE_LINK, "doc_type": "SOW"},
        headers=h(people, "owner"),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


# ---------------------------------------------------------------------------
# Add
# ---------------------------------------------------------------------------
def test_owner_adds_document(sow, people):
    assert sow["title"] == "Website SOW"
    assert sow["url"] == DRIVE_LINK
    assert sow["doc_type"] == "SOW"
    assert sow["added_by"]["id"] == people["owner"][0]


def test_doc_type_defaults_to_other(client, people, project_id):
    response = client.post(docs_url(project_id), json={"title": "Notes", "url": DRIVE_LINK}, headers=h(people, "owner"))
    assert response.status_code == 201
    assert response.json()["data"]["doc_type"] == "Other"


def test_member_cannot_add_document(client, people, project_id):
    response = client.post(docs_url(project_id), json={"title": "SOP", "url": DRIVE_LINK}, headers=h(people, "member"))
    assert response.status_code == 403
    assert response.json()["message"] == "Only the project owner can add or remove documents"


def test_outsider_cannot_add_document(client, people, project_id):
    response = client.post(docs_url(project_id), json={"title": "SOP", "url": DRIVE_LINK}, headers=h(people, "outsider"))
    assert response.status_code == 403


@pytest.mark.parametrize(
    "bad_url",
    [
        "javascript:alert(document.cookie)",   # XSS attempt
        "http://drive.google.com/file/d/abc",  # not encrypted
        "drive.google.com/file/d/abc",         # no scheme
        "https://",                            # no host
        "https://drive.google.com/a b",        # space inside
        "ftp://files.example.com/sow.pdf",
    ],
)
def test_only_https_links_are_accepted(client, people, project_id, bad_url):
    response = client.post(docs_url(project_id), json={"title": "SOW", "url": bad_url}, headers=h(people, "owner"))
    assert response.status_code == 422
    assert response.json()["errors"][0]["message"] == "Link must be a valid https:// URL"


def test_add_document_validation(client, people, project_id):
    owner = h(people, "owner")
    assert client.post(docs_url(project_id), json={"title": "x", "url": DRIVE_LINK}, headers=owner).status_code == 422
    assert client.post(docs_url(project_id), json={"title": "SOW", "url": DRIVE_LINK, "doc_type": "PDF"}, headers=owner).status_code == 422
    assert client.post(docs_url(project_id), json={"title": "SOW"}, headers=owner).status_code == 422


def test_add_document_to_missing_project_returns_404(client, people):
    response = client.post(docs_url(9999), json={"title": "SOW", "url": DRIVE_LINK}, headers=h(people, "owner"))
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------
def test_member_lists_documents_newest_first(client, people, project_id, sow):
    client.post(docs_url(project_id), json={"title": "Team SOP", "url": DRIVE_LINK, "doc_type": "SOP"}, headers=h(people, "owner"))
    response = client.get(docs_url(project_id), headers=h(people, "member"))
    assert response.status_code == 200
    assert [d["title"] for d in response.json()["data"]] == ["Team SOP", "Website SOW"]


def test_outsider_cannot_list_documents(client, people, project_id, sow):
    response = client.get(docs_url(project_id), headers=h(people, "outsider"))
    assert response.status_code == 403
    assert response.json()["message"] == "Only project members can view this project's documents"


def test_documents_require_login(client, project_id):
    assert client.get(docs_url(project_id)).status_code == 401


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------
def test_owner_deletes_document(client, people, project_id, sow):
    response = client.delete(f"{docs_url(project_id)}/{sow['id']}", headers=h(people, "owner"))
    assert response.status_code == 200
    assert client.get(docs_url(project_id), headers=h(people, "owner")).json()["data"] == []


def test_member_cannot_delete_document(client, people, project_id, sow):
    assert client.delete(f"{docs_url(project_id)}/{sow['id']}", headers=h(people, "member")).status_code == 403


def test_delete_missing_document_returns_404(client, people, project_id):
    assert client.delete(f"{docs_url(project_id)}/9999", headers=h(people, "owner")).status_code == 404


def test_cannot_delete_through_another_project(client, people, project_id, sow):
    # owner has a second project; the SOW belongs to the first one
    other = client.post("/api/projects", json={"name": "Mobile"}, headers=h(people, "owner")).json()["data"]["id"]
    response = client.delete(f"{docs_url(other)}/{sow['id']}", headers=h(people, "owner"))
    assert response.status_code == 404
    assert len(client.get(docs_url(project_id), headers=h(people, "owner")).json()["data"]) == 1


def test_deleting_project_deletes_its_documents(client, db_session, people, project_id, sow):
    from app.models import ProjectDocument

    assert client.delete(f"/api/projects/{project_id}", headers=h(people, "owner")).status_code == 200
    db_session.expire_all()
    assert db_session.query(ProjectDocument).count() == 0
