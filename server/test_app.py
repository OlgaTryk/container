import os
import sys
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

@pytest.fixture
def client():
    #create test database
    test_engine = create_engine("sqlite:///:memory:")
    with patch("app.create_engine", return_value=test_engine):
        from app import create_app
        app = create_app()
        app.config.update({"TESTING": True})
        with app.test_client() as test_client:
            yield test_client


# Helpers
def add_user(client, username="GnomeEnjoyer", email="gnome@example.com", password="123pass"):
    return client.post("/users", json={"username":username, "email":email, "password": password})

def add_gnome(client, name="Papa Krasnal", desc="Najstarszy w mieście", location="51.107175, 17.031997|Świdnicka", image="papa.png"):
    return client.post("/gnomes", json={"name":name, "description":desc, "location":location, "image":image})

def add_achievement(client, name="Dobry początek", condition="Odwiedzono pierwszego krasnala"):
    return client.post("/achievements", json={"name":name, "condition":condition})

# User tests

def test_add_user(client):
    response = add_user(client)
    assert response.status_code == 201
    assert "id" in response.json

def test_get_users(client):
    add_user(client)
    response = client.get("/users")
    assert response.status_code == 200
    assert len(response.json["users"]) == 1
    assert response.json["users"][0]["username"] == "GnomeEnjoyer"

def test_get_user(client):
    user_id = add_user(client).json["id"]
    response = client.get(f"users/{user_id}")
    assert response.status_code == 200
    assert response.json["user"]["email"] == "gnome@example.com"

def test_get_user_fail(client):
    response = client.get("/users/100")
    assert response.status_code == 404

def test_update_user(client):
    user_id = add_user(client).json["id"]
    response = client.put(f"users/{user_id}", json={"email":"new@email.com"})
    assert response.status_code == 200

    new_user = client.get(f"/users/{user_id}")
    assert new_user.json["user"]["username"] == "GnomeEnjoyer"
    assert new_user.json["user"]["email"] == "new@email.com"

def test_delete_user(client):
    user_id = add_user(client).json["id"]
    response = client.delete(f"users/{user_id}")
    assert response.status_code == 200

    response2 = client.get(f"users/{user_id}")
    assert response2.status_code == 404

#Gnome tests

def test_add_gnome(client):
    response = add_gnome(client)
    assert response.status_code == 201

def test_get_gnomes(client):
    add_gnome(client)
    response = client.get("/gnomes")
    assert response.status_code == 200
    assert len(response.json["gnomes"]) == 1

def test_get_gnome_fail(client):
    response = client.get("/gnome/100")
    assert response.status_code == 404

def test_update_gnome(client):
    add_gnome(client)
    gnome_id = client.get("/gnomes").json["gnomes"][0]["id"]
    response = client.put(f"gnomes/{gnome_id}", json={"name":"Krasnal Major"})
    assert response.status_code == 200

    new_gnome = client.get(f"/gnomes/{gnome_id}")
    assert new_gnome.json["gnome"]["description"] == "Najstarszy w mieście"
    assert new_gnome.json["gnome"]["name"] == "Krasnal Major"

def test_delete_gnome(client):
    add_gnome(client)
    gnome_id = client.get("/gnomes").json["gnomes"][0]["id"]
    response = client.delete(f"delete_gnome/{gnome_id}")
    assert response.status_code == 200

    response2 = client.get(f"gnome/{gnome_id}")
    assert response2.status_code == 404

def test_gnome_visit(client):
    user_id = add_user(client).json["id"]
    add_gnome(client)
    gnome_id = client.get("/gnomes").json["gnomes"][0]["id"]

    response = client.post(f"/users/{user_id}/gnomes/{gnome_id}")
    assert response.status_code == 200

    visited = client.get(f"/users/{user_id}/gnomes")
    assert len(visited.json["gnomes"]) == 1
    assert visited.json["gnomes"][0]["id"] == gnome_id

def test_gnome_visit_user_fail(client):
    add_gnome(client)
    gnome_id = client.get("/gnomes").json["gnomes"][0]["id"]
    response = client.post(f"/users/100/gnomes/{gnome_id}")
    assert response.status_code == 404

#Achievement tests

def test_add_achievement(client):
    response = add_achievement(client)
    assert response.status_code == 201

def test_list_achievements(client):
    add_achievement(client)
    response = client.get("/achievements")
    assert response.status_code == 200
    assert len(response.json["achievements"]) == 1
    assert response.json["achievements"][0]["name"] == "Dobry początek"

def test_unlock_achievement(client):
    user_id = add_user(client).json["id"]
    add_achievement(client)
    achievement_id = client.get("/achievements").json["achievements"][0]["id"]

    response = client.post(f"/users/{user_id}/achievements/{achievement_id}")
    assert response.status_code == 200

    unlocked = client.get(f"/users/{user_id}/achievements/{achievement_id}")
    assert unlocked.status_code == 200
    assert len(unlocked.json["achievement"]) == 1
    assert unlocked.json["achievement"][0]["id"] == achievement_id
