# Part 3: Ship the packages

Ship every package using its label with `POST /packages/{package_id}/ship`, and
print one line per shipped package:

```
<package_id> <tracking_number>
```

Some ship requests will fail. When a request fails:

1. Print the status code and the error message.
2. Do exactly what the error message tells you to do.
3. Keep going until the package ships.

Every package should end up shipped. Do not create more labels than you need.

Start from a clean server before a full run: `python check.py --reset`
(or restart the server and export the new token).

Run `python check.py` when you think you are done.

## Variant: batch shipping

Another reported version of this part ships packages in bulk with
`POST /batch/ship` instead (see API.md). Each package in a batch succeeds or
fails on its own, so read every result, fix what failed the way its error
message says, and resend only those packages. Try this as a second run.
