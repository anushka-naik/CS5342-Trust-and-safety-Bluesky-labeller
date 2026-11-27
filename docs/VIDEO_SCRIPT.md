# Video script and recording plan

Target: about 10 to 11 minutes. Times assume a natural pace of ~165 words per minute plus about 75 seconds of live demo.

## What the graders look for (rubric) and where it happens

| Rubric item | Points | Covered on |
|---|---|---|
| Harm + why it matters; policy clear enough to know when each label applies (1.1) | 6 | Slides 2 to 4 |
| Implementation challenge and how code/policy changed (1.3) | 6 | Slide 7, slide 12 (fresh data) |
| Demo: labeler takes input, produces visible output (1.4, 3.2) | 2 + 1 | Slide 10, **live terminal** |
| Technical overview: input → decision logic → output (1.5) | 4 | Slides 5 and 6 |
| Ethics: consequence, who is affected, why, mitigation (1.6) | 7 | Slide 15 |
| Data collection/labeling, test design and why it fits (2.1 to 2.3) | 18 | Slides 8 and 9 |
| Results, error analysis with examples, efficiency (2.4, 2.5) | 23 | Slides 11 to 14 |
| Future improvements (2.6) | 4 | Slide 16 |
| Story, every member speaks, good slides (3.1, 3.3, 3.4) | 4 | Whole video |

## Timing

| # | Slide | Speaker | Time |
|---|---|---|---|
| 1 | Who is really behind this account? | Melody | 0.4 min |
| 2 | Impersonation is cheap on Bluesky, and costly for everyone else | Melody | 0.5 min |
| 3 | Copy the name, borrow the trust, cash it in | Melody | 0.5 min |
| 4 | Three hedged labels on the author account | Melody | 0.7 min |
| 5 | Five steps from account to label | Heloise | 0.9 min |
| 6 | Same name, opposite verdicts | Heloise | 0.6 min |
| 7 | Matching was easy. Deciding was the hard part. | Heloise | 0.8 min |
| 8 | 674 cases, 570 of them real | Huiying | 0.8 min |
| 9 | Built to catch a labeler fooling itself | Huiying | 0.8 min |
| 10 | Run it yourself | Huiying | 1.9 min |
| 11 | No false accusations on test; 0.67 recall on unseen data | Anushka | 0.5 min |
| 12 | Test scores overstate. The extra cues help, but less. | Anushka | 0.6 min |
| 13 | Misses are thin evidence; false alarms are near-names | Anushka | 0.6 min |
| 14 | Fast enough for the firehose on one core | Anushka | 0.5 min |
| 15 | Who gets hurt if we are wrong? | Melody | 0.8 min |
| 16 | Next steps toward a deployable labeler | Anushka | 0.5 min |
| | **Total** | | **11.4 min** |

Per speaker: Melody 2.9 min, Heloise 2.3 min, Huiying 3.5 min, Anushka 2.7 min

## How to record

1. **Before recording**, on the demo computer: unzip the repo, open a terminal in `bluesky-impersonation-labeler/`, run `python evaluate.py` once, and run the live command once to make sure the internet works: `python policy_proposal_labeler.py --url https://bsky.app/profile/kateiphang.bsky.social/post/3lxnkxsagdk2x --explain`. Make the terminal font large (about 20pt).
2. **Record in one Zoom call** with all four members (or record each part and join the clips). Open the deck in Present mode; each speaker shares their own slides and talks from the notes below. Cameras on is optional, but every member's voice must be heard.
3. **Demo (slide 10):** Huiying switches the share to the terminal and runs, in order: `python test_labeler.py` (scroll to `199/202 correct (98.5%)`), `python test_labeler.py --show errors --explain` (one or two explanations), the live `--url` command above (labels it possible-impersonation), and `python -m pytest -q` (`140 passed`). If the internet fails, use the offline command in the notes instead. The commands must run on screen; screenshots do not count as real-time.
4. **Keep it near 10 to 12 minutes.** If long, shorten the notes for slides 5, 9 and 14 slightly; never cut the demo, ethics, ablation or fresh-data slides.
5. **Export and submit:** the video file (or link), the slides PDF (`Group5_A3_Slides.pdf`, or download from the deck's Share › Export), the report PDF and the code zip.

## Script (speaker notes)

### 1. Who is really behind this account? (Melody)

MELODY: Hi, we are Group 5. Our labeler flags deceptive impersonation on Bluesky: accounts that copy a real person or brand to mislead people. Over the next ten minutes we cover the harm and our policy, how the labeler works and how we iterated on it, how we tested it with a live demo, our results, and the ethics of deploying it.

### 2. Impersonation is cheap on Bluesky, and costly for everyone else (Melody)

MELODY: Deceptive impersonation means using another person's or organisation's identity so that people believe the account is them, or speaks for them. Bluesky received about fourteen thousand impersonation reports last year, and impostor scams cost US consumers almost three billion dollars in 2024. Bluesky is especially exposed: handles are domains that anyone can buy, display names are free text and are what you see first, and an account can rename itself whenever it likes. When we searched the public API for thirty-nine well-known identities, we found eighty-seven live impostor accounts.

### 3. Copy the name, borrow the trust, cash it in (Melody)

MELODY: Our A2 feedback asked for a clearer ABC analysis, so here it is with real accounts from our data. The actors are scammers, engagement farmers and squatters. The behaviour is consistent: a lookalike handle, an exact copy of the display name, often a copied bio. For example, kateiphang, with the i and e swapped, copies Katie Phang's name and bio and reposts her. The content is fake wallet downloads, giveaways and Telegram lures. One important detail: the victims respond with warning posts, and those warnings must never be labeled.

### 4. Three hedged labels on the author account (Melody)

MELODY: Our policy has a three-part test from A2: the account copies the identity cues of a protected person or organisation, a reasonable user could be misled, and it doesn't disclose being unofficial. The labeler looks at the post's author account and gives at most one of three deliberately hedged labels. possible-impersonation is the accusatory one. disclosed-unofficial is an informational badge for parody, fan and bot accounts, because Bluesky truncates bios and hides their disclosure. unverified-official-claim is for accounts that say they're official but can't back it up. Just as important is what we never label: the real account, its subdomains, verified accounts, victims, employees, and people who simply share a name. Now Heloise will explain how it works.

### 5. Five steps from account to label (Heloise)

HELOISE: Here's how the labeler works. The input is a post URL, fetched live from the public API, or a row of our CSV offline. Step one stops early if the account is authentic: its DID matches our registry, it's on an official domain, or it's Bluesky-verified. Step two measures resemblance: does the handle contain a protected stem exactly, with generic words like "news" or "official", one typo away, or after folding lookalike characters such as zero-for-o or Cyrillic letters? Does the display name match? Did it copy the real bio? Step three checks context: is it disclosed as parody, fan or bot, in any of several languages, and is the post a victim's report? Step four adds deception cues. Step five sums everything into a risk score. At 0.50 or above it applies the label; between 0.40 and 0.50 it sends the account to human review, the two-reviewer step from our A2 proposal.

### 6. Same name, opposite verdicts (Heloise)

HELOISE: Every decision prints an evidence trail. At the top is a real impostor: the handle is one transposition away from katiephang, the display name is identical, and the bio copies phrases from the real bio, for a total risk of 1.05. Below is the real Wario64 posting a warning about an impostor that used a zero instead of an o. Its DID is in our registry, so it stops at step one, and its warning text can never count against it. These trails make the labeler auditable and support appeals.

### 7. Matching was easy. Deciding was the hard part. (Heloise)

HELOISE: Our biggest challenge: matching lookalikes was easy, deciding was hard. This chart adds one component at a time. Lookalike matching alone makes precision worse, 0.28, because it flags every parody, fan account and even the real accounts. So we wrote the exclusions into the policy first: authenticity, verification, disclosure and victim reports, giving 0.88. A weighted risk score with a human-review band cuts false accusations from five to one. The last two components came from our own failures: profile cues from the red team's misses, like blank-profile clones and scams hiding behind a "parody" label, and extended cues from new data, like wallet phishing and disclosures in other languages. The full labeler makes no false accusations on test and finds 95 percent of impostors. Huiying will explain how we tested that honestly.

### 8. 674 cases, 570 of them real (Huiying)

HUIYING: The 150 handoff posts had zero confirmed impersonators, so they can measure false positives but not recall. So we searched the public API for each protected identity, which returns what a user sees: the real account, bots, parodies, fans, employees and real impostors. Those 191 accounts are dev and test. Then we collected two fresh sets for identities we had never sampled, 165 and then 64 accounts, each labelled and hashed before any labeler ran on it. Plus 80 flagged synthetic and 24 red-team cases. Every row has a gold label from a six-step rubric with a rationale; rows missing evidence are marked ambiguous and excluded by a rule set beforehand. As a cross-check, Bluesky's own moderators label 20 of the 273 real accounts we saw as impersonation, and we had called none of those legitimate.

### 9. Built to catch a labeler fooling itself (Huiying)

HUIYING: We built the test so the labeler couldn't fool us. Dev and test are split by account, so no account is on both sides. But they come from the same searches, so for each fresh set we followed a fixed order: collect, label, hash the file, freeze the labeler, and only then score it once. A unit test fails if a fresh file is edited later, and another checks that the submitted code makes exactly the decisions of that single run. Most cases are hard negatives, since false accusations are the costliest error, and real and synthetic results are reported separately. We measure per-label precision, recall and F1 with confidence intervals, false accusations, how many impostors are labeled or sent to review, and speed, memory and network cost.

### 10. Run it yourself (Huiying)

HUIYING (screen recording): Now the demo. [Run python test_labeler.py and scroll: gold versus predicted for every test case, ending with 98.5 percent accuracy.] [Run it with --show errors --explain to show the evidence trail for the misses.] [Run policy_proposal_labeler.py with --url on the kateiphang post: it fetches the real post live from Bluesky and labels it possible-impersonation; Bluesky's own moderators also labeled this account. If the internet is down, use the offline version instead: --handle nintendoamerlca.bsky.social --display-name "Nintendo of America" --explain, an l-for-i lookalike.] [Run python -m pytest -q: 140 tests pass.] [Optional: run stress_test.py --accounts 2000 to show dry-run label emission.] Anushka will now walk through the results.

### 11. No false accusations on test; 0.67 recall on unseen data (Anushka)

ANUSHKA: Results for the full labeler. On test, possible-impersonation precision is 1.0, no false accusations among 164 legitimate accounts, and recall is 0.95, beating our A2 targets of 95 and 80 percent. But test comes from the same searches as dev, so the number we trust most is fresh-2: new identities, collected after the labeler was frozen, scored once. There, precision is 0.92, recall 0.67, and 89 percent of impostors are labeled or sent to human review.

### 12. Test scores overstate. The extra cues help, but less. (Anushka)

ANUSHKA: This chart is the key lesson. The core risk score had 0.79 recall on test, but on fresh-1, eighteen identities nobody had looked at, it found only 26 percent of impostors. We fixed those misses as classes, not cases: blank-profile clones, wallet phishing, and disclosures in Portuguese, Spanish or Japanese. Because fresh-1 shaped those cues, we sealed fresh-2 and scored it once: recall is 0.67 for the full labeler against 0.44 for the core risk score, with higher precision. Real progress, smaller than test suggests, and that's the number we report.

### 13. Misses are thin evidence; false alarms are near-names (Anushka)

ANUSHKA: What does the labeler still get wrong? Four of the six fresh-2 misses copy the name but have their own short bio, like "Angelina Jolie" with "life fast, die tomorrow". They score 0.40 and go to human review on purpose, because a real namesake looks the same. The other two are lures without a strong lookalike: a "private page" romance lure and a fake Coinbase help desk. Our false accusations are near-names: a media-literacy account called "Taylor Swift News", and on dev, the user boogie, one letter from google, with a link, exactly on the threshold. We left these unfixed, so the held-out number stays honest.

### 14. Fast enough for the firehose on one core (Anushka)

ANUSHKA: Efficiency. Offline, a decision takes about four milliseconds with no network calls. The two-typo search is the expensive part, so it uses a bounded edit distance that stops as soon as a candidate is out of range. Peak memory is about two megabytes. Live, it costs three HTTP requests per new account. The stress test emitted 532 dry-run label events and scored ten thousand accounts at about 190 per second on one core: over sixteen million a day.

### 15. Who gets hurt if we are wrong? (Melody)

MELODY: Deploying this raises real ethical questions. First, false labels: the people most at risk are namesakes, small creators and people writing in non-Latin scripts. So our labels are hedged, borderline cases go to humans, labels can be appealed and reversed, and we never treat someone's script as suspicious on its own. Second, weaponisation: an attacker could try to get themselves added to the registry, or mass-report a rival. Registry entries need DID or domain evidence, and report volume is not a signal. Third, inequity: a registry protects people who are already well known, so deployment needs an open, audited nomination process. Finally, a label could point harassers at an account, so we label accounts rather than people, use only public data, and never emitted labels on the real accounts we studied.

### 16. Next steps toward a deployable labeler (Anushka)

ANUSHKA: Our next steps follow from the errors: a detector for fan pages that talk about someone in the third person, scam cues for romance lures and fake help desks, and more evidence required for short names like google. New signals: avatar hashing and firehose ingestion of profile updates. And every improvement we claim should be checked on a new fresh set, with human double annotation, then a live pilot measuring appeal reversals. Thank you! Everything to reproduce our results is in the README.
