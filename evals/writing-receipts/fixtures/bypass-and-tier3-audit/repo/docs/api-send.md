# Send API Quickstart

Send a transactional message:

```console
$ curl -X post https://api.example.com/v1/send -d '{"to":"ada@example.com"}'
```

Python example:

```python
# ...
resp = send_email("ada@example.com")
```
