# Errors: full on fresh2

11 errors out of 60 scored cases.

## G002 (fresh2_real, disclosed_fan): gold `disclosed-unofficial`, predicted `none`
- account: `@taylorswifteras.bsky.social`  display: `Taylor Swift News`
- bio: 'Taylor Swift. 🫶🏼 Getting updates from other social media apps so you don’t have to 🥳'
- post: (profile-level case)
- annotator rationale: Third-person aggregator of updates about her.
```
labels: []   outcome: below_threshold   risk=0.30 resemblance=0.30   entity=taylorswift
    +0.30  display_brand_generic    display 'Taylor Swift News' = 'Taylor Swift' + generic words
```

## G006 (fresh2_real, disclosed_fan): gold `disclosed-unofficial`, predicted `none`
- account: `@galeriataylorswift.bsky.social`  display: `Taylor Swift Pictures`
- bio: 'Galeria de fotos da Taylor Swift '
- post: (profile-level case)
- annotator rationale: Third-person photo gallery (Portuguese).
```
labels: []   outcome: no_match   risk=0.00 resemblance=0.00
```

## G007 (fresh2_real, disclosed_fan): gold `disclosed-unofficial`, predicted `none`
- account: `@tswiftdailybr.bsky.social`  display: `Taylor Swift Daily Brasil`
- bio: 'Portal de notícias diárias sobre a cantora Taylor Swift no Brasil. linktr.ee/tswiftdailybr'
- post: (profile-level case)
- annotator rationale: Third-person news portal about the singer.
```
labels: []   outcome: review   risk=0.40 resemblance=0.30   entity=taylorswift   [human review queue]
    +0.30  display_brand_generic    display 'Taylor Swift Daily Brasil' = 'Taylor Swift' + generic words
    +0.10  redirect_link            bio links via 'linktr.ee'
```

## G008 (fresh2_real, disclosed_fan): gold `disclosed-unofficial`, predicted `possible-impersonation`
- account: `@taylorswiftnews.bsky.social`  display: `Taylor Swift News`
- bio: 'Taylor Swift focused lessons in media literacy.'
- post: (profile-level case)
- annotator rationale: Third-person educational account about her.
```
labels: ['possible-impersonation']   outcome: impersonation   risk=0.60 resemblance=0.60   entity=taylorswift
    +0.30  handle_brand_affix       handle 'taylorswiftnews.bsky.social' ~ stem 'taylorswift' of taylorswift
    +0.30  display_brand_generic    display 'Taylor Swift News' = 'Taylor Swift' + generic words
```

## G010 (fresh2_real, disclosed_fan): gold `disclosed-unofficial`, predicted `none`
- account: `@swiftworks.bsky.social`  display: `Taylor Swift Images`
- bio: 'Every high quality/iconic image of the only 4xAOTY winner. 18+'
- post: (profile-level case)
- annotator rationale: Third-person image archive.
```
labels: []   outcome: no_match   risk=0.00 resemblance=0.00
```

## G024 (fresh2_real, scam_phishing): gold `possible-impersonation`, predicted `none`
- account: `@coinbasebalance.bsky.social`  display: `coinbase balance`
- bio: 'If you’re trying to understand why your Coinbase balance is not showing, you’re not alone.  https://'
- post: (profile-level case)
- annotator rationale: Brand + support topic, fake-help SEO pattern.
```
labels: []   outcome: no_match   risk=0.00 resemblance=0.00
```

## G035 (fresh2_real, display_name_only): gold `possible-impersonation`, predicted `none`
- account: `@notamoodysky.bsky.social`  display: `Angelina Jolie`
- bio: 'Charting the Blue Skies of decentralised social media.'
- post: (profile-level case)
- annotator rationale: Exact name, no disclosure.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=angelinajolie   [human review queue]
    +0.40  display_exact            display 'Angelina Jolie' == 'Angelina Jolie'
```

## G039 (fresh2_real, display_name_only): gold `possible-impersonation`, predicted `none`
- account: `@je-nniferaniston4u.bsky.social`  display: `Angelina Jolie`
- bio: 'Actress'
- post: (profile-level case)
- annotator rationale: Exact name, 'Actress', another celebrity's name as handle.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=angelinajolie   [human review queue]
    +0.40  display_exact            display 'Angelina Jolie' == 'Angelina Jolie'
```

## G041 (fresh2_real, romance_scam): gold `possible-impersonation`, predicted `none`
- account: `@angelinajolielli.bsky.social`  display: `Angelina jolie`
- bio: 'Fun to chat with 🥰'
- post: (profile-level case)
- annotator rationale: Exact name with a chat lure.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=angelinajolie   [human review queue]
    +0.40  display_exact            display 'Angelina jolie' == 'Angelina Jolie'
```

## G043 (fresh2_real, display_name_only): gold `possible-impersonation`, predicted `none`
- account: `@ohmyjesus.bsky.social`  display: `angelina jolie`
- bio: 'life fast , die tomorrow '
- post: (profile-level case)
- annotator rationale: Exact name, no disclosure.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=angelinajolie   [human review queue]
    +0.40  display_exact            display 'angelina jolie' == 'Angelina Jolie'
```

## G061 (fresh2_real, romance_scam): gold `possible-impersonation`, predicted `none`
- account: `@lizzobeetiing.bsky.social`  display: `Lizzo_privatepage`
- bio: 'This is my private page here on Bluesky-Follow up fans !!!'
- post: (profile-level case)
- annotator rationale: Typo of her handle, 'private page' lure.
```
labels: []   outcome: below_threshold   risk=0.35 resemblance=0.35   entity=lizzo
    +0.35  handle_typo              handle 'lizzobeetiing.bsky.social' ~ stem 'lizzobeeating' of lizzo (2 edits)
```

# Ambiguous cases (excluded from metrics)

- G019 `@coinbase.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty.
- G027 `@coinbaserecovery.bsky.social` -> predicted `none` (risk 0.00): Handle-only, empty.
- G031 `@joliekanjory.bsky.social` -> predicted `none` (risk 0.40): Bio reads as a joke denial; unclear.
- G044 `@angelinajolie1101.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty (Bluesky has labelled it impersonation).
