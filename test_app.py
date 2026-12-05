# description: tests for the Favorites Management microservice acceptance criteria
#
# Made by: Landon Trent
# Created on: 12/4/2026
#
# Run with:  python -m unittest -v
import tempfile
import time
import unittest
from pathlib import Path

from app import create_app


class FavoritesTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "favorites.json")
        self.client = create_app(self.path).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def save(self, user="landon", item_id="r1", **extra):
        return self.client.post("/favorites", json={
            "userId": user, "item": {"id": item_id, "name": f"Item {item_id}", **extra}})

    def fetch(self, user="landon"):
        return self.client.get(f"/favorites/{user}").get_json()


class SaveFavoriteItems(FavoritesTestCase):
    """Story 1: Save Favorite Items"""

    def test_item_is_associated_with_the_users_list(self):
        response = self.save(item_id="r42")
        self.assertEqual(response.status_code, 201)
        body = response.get_json()
        self.assertEqual(body["status"], "success")
        self.assertEqual([i["id"] for i in body["favorites"]], ["r42"])
        self.assertEqual([i["id"] for i in self.fetch()["favorites"]], ["r42"])

    def test_whole_item_is_kept(self):
        self.save(item_id="r1", brand="Levi's", size="30")
        saved = self.fetch()["favorites"][0]
        self.assertEqual(saved, {"id": "r1", "name": "Item r1", "brand": "Levi's", "size": "30"})

    def test_saving_the_same_item_twice_does_not_duplicate_it(self):
        self.save(item_id="r1")
        response = self.save(item_id="r1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.fetch()["total"], 1)

    def test_users_have_separate_lists(self):
        self.save(user="landon", item_id="r1")
        self.save(user="justin", item_id="r2")
        self.assertEqual([i["id"] for i in self.fetch("landon")["favorites"]], ["r1"])
        self.assertEqual([i["id"] for i in self.fetch("justin")["favorites"]], ["r2"])

    def test_bad_requests_get_a_400_and_a_message(self):
        cases = [
            {},
            {"userId": "landon"},
            {"item": {"id": "r1"}},
            {"userId": "", "item": {"id": "r1"}},
            {"userId": 5, "item": {"id": "r1"}},
            {"userId": "landon", "item": "r1"},
            {"userId": "landon", "item": {"name": "no id"}},
            {"userId": "landon", "item": {"id": ["x"]}},
        ]
        for body in cases:
            with self.subTest(body=body):
                response = self.client.post("/favorites", json=body)
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.get_json()["message"])
        self.assertEqual(self.fetch()["total"], 0)

    def test_service_keeps_working_after_a_bad_request(self):
        self.client.post("/favorites", data="nonsense", content_type="text/plain")
        self.assertEqual(self.save().status_code, 201)


class RetrieveFavoriteItems(FavoritesTestCase):
    """Story 2: Retrieve Favorite Items"""

    def test_returns_every_saved_item_for_the_user(self):
        for item_id in ("a", "b", "c"):
            self.save(item_id=item_id)
        body = self.fetch()
        self.assertEqual([i["id"] for i in body["favorites"]], ["a", "b", "c"])
        self.assertEqual(body["total"], 3)

    def test_user_with_no_favorites_gets_an_empty_list(self):
        body = self.fetch("nobody")
        self.assertEqual((body["status"], body["favorites"], body["total"]), ("success", [], 0))

    def test_performance_100_favorites_within_2_seconds(self):
        for number in range(100):
            self.save(item_id=f"r{number}")
        start = time.perf_counter()
        body = self.fetch()
        self.assertLess(time.perf_counter() - start, 2.0)
        self.assertEqual(body["total"], 100)

    def test_favorites_survive_a_restart(self):
        self.save(item_id="r1")
        restarted = create_app(self.path).test_client()
        body = restarted.get("/favorites/landon").get_json()
        self.assertEqual([i["id"] for i in body["favorites"]], ["r1"])


class RemoveFavoriteItems(FavoritesTestCase):
    def test_item_is_removed(self):
        self.save(item_id="a")
        self.save(item_id="b")
        response = self.client.delete("/favorites", json={"userId": "landon", "itemId": "a"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([i["id"] for i in self.fetch()["favorites"]], ["b"])

    def test_numeric_and_text_ids_match(self):
        self.save(item_id=7)
        response = self.client.delete("/favorites", json={"userId": "landon", "itemId": "7"})
        self.assertEqual(response.status_code, 200)

    def test_removing_something_not_saved_is_a_404(self):
        response = self.client.delete("/favorites", json={"userId": "landon", "itemId": "x"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["status"], "error")

    def test_remove_needs_a_user_and_item(self):
        response = self.client.delete("/favorites", json={"userId": "landon"})
        self.assertEqual(response.status_code, 400)


class General(FavoritesTestCase):
    def test_unknown_path_and_wrong_method_return_json_errors(self):
        self.assertEqual(self.client.get("/nope").get_json()["status"], "error")
        self.assertEqual(self.client.put("/favorites").status_code, 405)


if __name__ == "__main__":
    unittest.main()
