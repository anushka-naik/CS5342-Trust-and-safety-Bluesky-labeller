# Running as a real Bluesky labeler

Everything in the evaluation runs offline. These steps are only needed to
emit labels to the network. **Do not emit labels on the real accounts in
`data.csv`**: use test posts from your own accounts.

1. **Labeler account.** Create a Bluesky account for the labeler and set it
   up as a labeler (e.g. `npx @skyware/labeler setup`, or Ozone). Declare
   the three label values with English descriptions:
   * `possible-impersonation`, severity `alert`, blurs `none`, default setting `warn`
   * `disclosed-unofficial`, severity `inform`, default `show`
   * `unverified-official-claim`, severity `inform`, default `show`
2. **Credentials.** `pip install atproto python-dotenv`, then create `.env`:
   ```
   USERNAME=yourlabeler.bsky.social
   PW=xxxx-xxxx-xxxx-xxxx      # an app password, never the main password
   LABELER_DID=did:plc:...     # optional
   ```
3. **Emit.** `python test_labeler.py my_test_posts.csv --live --emit ozone`
   (CSV columns: `url,expected_label`). Add `--account-labels` to also label
   the author account, which matches our policy's unit of analysis.
4. **Verify.** Subscribe to the labeler from a second account and open the
   test posts.

## Production notes
* **Input.** Subscribe to the firehose / Jetstream for `app.bsky.actor.profile`
  updates (new names and bios) and new accounts, rather than every post:
  impersonation is a property of the profile, so profile events are a far
  smaller stream than posts.
* **Cost.** About 4 ms per decision on one core with no network calls once the
  profile is in hand (`results/metrics.json`); about 190 decisions/s warm in the
  10,000-account scale test, i.e. more than 16M per day on one core (`results/stress_test.json`). Cost grows
  with the registry (51 identities); a stem index would make it sub-linear. Live fetching costs 3 HTTP requests per new
  account (profile, PLC history, post), cached per DID.
* **Human review.** Decisions with `needs_human_review=True` (risk 0.40 to 0.50)
  should go to an Ozone queue rather than being labeled.
* **Appeals.** Labels can be negated (`negate_label_vals`); record the reason.
