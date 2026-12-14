import random

from locust import HttpUser, between, task

SALE_LINKS = []   # a few shared short codes, like one marketing email


class Shopper(HttpUser):
    wait_time = between(0.1, 0.5)   # each shopper clicks every 0.1-0.5 s

    def on_start(self):
        # Create 3 sale links once, shared by all shoppers
        while len(SALE_LINKS) < 3:
            r = self.client.post("/shorten", json={"url": "https://example.com/sale"})
            SALE_LINKS.append(r.json()["code"])

    @task
    def click_sale_link(self):
        code = random.choice(SALE_LINKS)
        self.client.get(f"/{code}", allow_redirects=False, name="/[code]")
