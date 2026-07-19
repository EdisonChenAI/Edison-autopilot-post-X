import importlib
import json
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("OPENAI_API_KEY", "test-openai-key")

auto_tweet = importlib.import_module("auto_tweet")


class FakeResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self.text = json.dumps(body)
        self._body = body

    def json(self):
        return self._body


class RecentTweetsTests(unittest.TestCase):
    def test_ignores_non_json_log_files(self):
        with tempfile.TemporaryDirectory() as directory:
            with open(os.path.join(directory, ".DS_Store"), "w") as file:
                file.write("not JSON")
            with open(
                os.path.join(directory, "20260719_120000.json"),
                "w",
                encoding="utf-8",
            ) as file:
                json.dump({"text": "Latest tweet"}, file)

            with patch.object(auto_tweet, "LOG_DIR", directory):
                self.assertEqual(auto_tweet.get_recent_tweets(), "Latest tweet")


class XquikPostingTests(unittest.TestCase):
    def test_returns_confirmed_tweet_id(self):
        response = FakeResponse(200, {"tweetId": "123"})
        with patch.dict(
            os.environ,
            {"XQUIK_ACCOUNT": "@example", "XQUIK_API_KEY": "test-key"},
        ):
            with patch.object(
                auto_tweet.requests,
                "post",
                return_value=response,
            ) as post:
                result = auto_tweet.post_tweet_with_xquik("Hello")

        self.assertEqual(result, "123")
        post.assert_called_once_with(
            "https://xquik.com/api/v1/x/tweets",
            headers={"Content-Type": "application/json", "x-api-key": "test-key"},
            json={"account": "@example", "text": "Hello"},
            timeout=30,
        )

    def test_preserves_pending_write_action(self):
        response = FakeResponse(202, {"writeActionId": "42"})
        with patch.dict(
            os.environ,
            {"XQUIK_ACCOUNT": "@example", "XQUIK_API_KEY": "test-key"},
        ):
            with patch.object(
                auto_tweet.requests,
                "post",
                return_value=response,
            ):
                result = auto_tweet.post_tweet_with_xquik("Hello")

        self.assertEqual(result, "write-action:42")


if __name__ == "__main__":
    unittest.main()
