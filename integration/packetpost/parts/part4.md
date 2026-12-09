# Part 4: Submit the manifest

Once every package has shipped, submit the end of day manifest with
`POST /manifests`.

`total_shipping_cost_cents` must be the sum of `shipping_cost_cents` for the
label each package was actually shipped with.

Print the `manifest_id` from the response.

Extra, if you have time: make the script safe to run a second time against
the same server without crashing. What does the API return when you try to
ship a package that already shipped?

Run `python check.py` again when you are done.
