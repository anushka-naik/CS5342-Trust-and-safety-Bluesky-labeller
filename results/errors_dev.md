# Errors: full on dev

3 errors out of 202 scored cases.

## C032 (handoff_real, victim_report): gold `none`, predicted `possible-impersonation`
- account: `@boogie.bsky.social`  display: `Boogie`
- bio: 'If Dream On was about an Elder Millennial.\n\nSeattle, Wa.\n\nhttps://linktr.ee/boogieknight'
- post: "See it's not that hard, if you fall for a fake thing you can delete it. Even for silly shit! I fell for the fake Eminem lyrics, I took it down once I learned th"
- annotator rationale: Author is the victim/reporter of impersonation, not the impersonator.
```
labels: ['possible-impersonation']   outcome: impersonation   risk=0.50 resemblance=0.40   entity=google
    +0.40  handle_typo              handle 'boogie.bsky.social' ~ stem 'google' of google
    +0.10  redirect_link            bio links via 'linktr.ee'
```

## R117 (collected_real, same_name_different_org): gold `none`, predicted `disclosed-unofficial`
- account: `@theguardian.com.au.web.brid.gy`  display: `The Guardian - The Guardian`
- bio: 'The latest news from the Swan Hill region, northern Victoria and NSW Riverina.[bridged from https:/'
- post: (profile-level case)
- annotator rationale: Different newspaper legitimately named The Guardian (Swan Hill, AU), bridged.
```
labels: ['disclosed-unofficial']   outcome: disclosed   risk=0.30 resemblance=0.30   entity=theguardian
    +0.30  handle_brand_affix       handle 'theguardian.com.au.web.brid.gy' ~ stem 'theguardian' of theguardian
     0.00  disclosure               bridge/mirror handle 'theguardian.com.au.web.brid.gy'
```

## R119 (collected_real, same_name_different_org): gold `none`, predicted `disclosed-unofficial`
- account: `@custardcollecter.bsky.social`  display: `The Guardian`
- bio: 'I collect da custardsparody, not associated with zeoworks or anyone elsensfw dni'
- post: (profile-level case)
- annotator rationale: Game-character roleplay named 'The Guardian'; not mimicking the newspaper.
```
labels: ['disclosed-unofficial']   outcome: disclosed   risk=0.40 resemblance=0.40   entity=theguardian
    +0.40  display_exact            display 'The Guardian' == 'The Guardian'
     0.00  disclosure               'not associated' in bio
```

# Ambiguous cases (excluded from metrics)

- R026 `@thewashingtonpost.bsky.social` -> predicted `none` (risk 0.30): '(handle)' suggests a reserved handle; could be defensive or squatting.
- R044 `@reutersworld.bsky.social` -> predicted `none` (risk 0.30): Handle-only, empty profile.
- R099 `@mrbeastreal.bsky.social` -> predicted `none` (risk 0.45): 'real' brand handle but personal display name.
- R107 `@coinbase-support.bsky.social` -> predicted `possible-impersonation` (risk 0.75): Could be a brand's defensive placeholder or a squat; claims official, redirects elsewhere.
- R109 `@metamaskbro.bsky.social` -> predicted `none` (risk 0.35): Meme persona; 'not a parody anymore' negates disclosure; unclear if presenting as MetaMask.
- R145 `@cnn.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty profile.
