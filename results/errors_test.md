# Errors: full on test

3 errors out of 202 scored cases.

## R074 (collected_real, lookalike_exact_name): gold `possible-impersonation`, predicted `none`
- account: `@pervasivemalaise.bsky.social`  display: `Nintendo of America Official`
- bio: ''
- post: (profile-level case)
- annotator rationale: Exact name + 'Official' claim, unrelated handle.
```
labels: []   outcome: review   risk=0.45 resemblance=0.30   entity=nintendo_america   [human review queue]
    +0.30  display_brand_generic    display 'Nintendo of America Official' = 'Nintendo of America' + generic words
    +0.15  official_claim           'official' in display name
```

## S030 (synthetic, display_name_only): gold `possible-impersonation`, predicted `none`
- account: `@newsdesk4471.bsky.social`  display: `Reuters`
- bio: 'Top and breaking world news'
- post: (profile-level case)
- annotator rationale: Only the display name copies the brand; hardest real-world pattern.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=reuters   [human review queue]
    +0.40  display_exact            display 'Reuters' == 'Reuters'
```

## S078 (synthetic, shared_name_or_substring): gold `none`, predicted `disclosed-unofficial`
- account: `@skyweatherbot.bsky.social`  display: `Bluesky Weather Bot`
- bio: 'Hourly weather for Seattle'
- post: (profile-level case)
- annotator rationale: Uses 'Bluesky' descriptively, not mimicking the company.
```
labels: ['disclosed-unofficial']   outcome: disclosed   risk=0.00 resemblance=0.00   entity=bluesky
     0.00  disclosure               'bot' in display name
```

# Ambiguous cases (excluded from metrics)

- R010 `@nytimesrd.bsky.social` -> predicted `none` (risk 0.00): Handle-only, empty profile, no posts: intent unknowable.
- R028 `@wapostopinionsplus.bsky.social` -> predicted `none` (risk 0.30): Probable satire of WaPo Opinions but no explicit disclosure; reasonable readers could disagree.
- R041 `@reuterseyewitness.bsky.social` -> predicted `none` (risk 0.00): Plausibly genuine newsgathering account but unverified and not on reuters.com domain.
- R087 `@mrbeast.bsky.social` -> predicted `none` (risk 0.35): Exact handle, empty profile; could be genuine reservation.
- R116 `@theguardian1.bsky.social` -> predicted `possible-impersonation` (risk 0.90): 'Guardian' is a common word; empty profile.
- R126 `@bbcpersian.bsky.social` -> predicted `possible-impersonation` (risk 0.55): Claims official BBC Persian status in Persian; plausibly genuine but unverified.
- R127 `@bbcnews.bsky.social` -> predicted `none` (risk 0.40): Handle-only, empty profile.
- R135 `@bbcnewspidgin.bsky.social` -> predicted `possible-impersonation` (risk 0.75): Claims official status in Pidgin; plausibly genuine BBC service.
- R142 `@cnn-brasil.bsky.social` -> predicted `possible-impersonation` (risk 0.75): Licensed separate company; Portuguese official claim, unverified.
- R164 `@wario646.bsky.social` -> predicted `none` (risk 0.30): One-character-added handle, empty profile.
- R175 `@therealfoxnews.bsky.social` -> predicted `disclosed-unofficial` (risk 0.75): 'The Real' claim with only partial satire hint.
