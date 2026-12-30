"""Stateless local text decision interface. Scripted mode never opens a socket."""

import http.client
import json
import time

from .researcher import scripted

MAX_COMPLETION = 64
MAX_REQUEST_BYTES = 16384
TIMEOUT_SECONDS = 30


class Driver:
    def __init__(self, limit, model=None, port=None, transport=None):
        self.limit = limit
        self.model = model
        self.port = port
        self.transport = transport or self.http
        self.calls = self.prompt_tokens = self.completion_tokens = self.unknown_usage = 0

    def http(self, payload):
        client = http.client.HTTPConnection("127.0.0.1", self.port, timeout=TIMEOUT_SECONDS)
        try:
            client.request(
                "POST", "/v1/chat/completions", json.dumps(payload), {"Content-Type": "application/json"}
            )
            response = client.getresponse()
            if response.status != 200:
                raise RuntimeError(f"Local server status {response.status}, stopping without retry")
            data = json.loads(response.read(65537))
            return data
        finally:
            client.close()

    def __call__(self, req):
        if self.calls >= self.limit:
            raise RuntimeError("Call cap reached")
        self.calls += 1
        if self.model is None:
            return dict(text=json.dumps(scripted(req)), model="scripted-v1", billed_usd=0)
        messages = [
            dict(role="system", content=req["system"]),
            dict(role="user", content=json.dumps(req["input"], sort_keys=True)),
        ]
        payload = dict(
            model=self.model,
            messages=messages,
            temperature=0.4,
            seed=req["seed"],
            max_tokens=MAX_COMPLETION,
            stream=False,
        )
        if len(json.dumps(payload).encode()) > MAX_REQUEST_BYTES:
            raise ValueError("Request cap exceeded, refusing to truncate a checkpoint")
        start = time.monotonic()
        try:
            response = self.transport(payload)
        except TimeoutError:
            self.unknown_usage += 1
            return dict(text="", error="timeout", seconds=time.monotonic() - start)
        if response.get("model") != self.model:
            raise ValueError("Wrong or missing local model identifier")
        usage = response.get("usage", {})
        counts = [usage.get(k) for k in ("prompt_tokens", "completion_tokens")]
        if any(type(v) is not int or v < 0 for v in counts) or counts[1] > MAX_COMPLETION:
            raise ValueError("Missing or out-of-contract token counts")
        self.prompt_tokens += counts[0]
        self.completion_tokens += counts[1]
        text = response["choices"][0]["message"].get("content")
        return dict(text=text, model=self.model, usage=usage, seconds=time.monotonic() - start)

    def usage(self):
        return dict(
            calls=self.calls,
            cap=self.limit,
            prompt_tokens=self.prompt_tokens,
            completion_tokens=self.completion_tokens,
            unknown_usage=self.unknown_usage,
            billed_usd=0 if not self.model else None,
        )
