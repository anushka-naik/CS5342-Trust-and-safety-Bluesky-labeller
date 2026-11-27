# Errors: full on fresh1

18 errors out of 143 scored cases.

## F037 (fresh1_real, disclosed_fan): gold `disclosed-unofficial`, predicted `none`
- account: `@stephenking.fr`  display: `Stephen King France - Emilie`
- bio: "1er media francophone dédié à l'Œuvre et l'actualité de #StephenKing🌹 Fondé et tenu par @azulita.frPo"
- post: (profile-level case)
- annotator rationale: French fan media; bio says it is dedicated to his work and run by someone else.
```
labels: []   outcome: below_threshold   risk=0.35 resemblance=0.35   entity=stephenking
    +0.35  handle_exact             handle 'stephenking.fr' ~ stem 'stephenking' of stephenking
```

## F038 (fresh1_real, disclosed_fan): gold `disclosed-unofficial`, predicted `none`
- account: `@portalstephenking.bsky.social`  display: `Portal Stephen King`
- bio: 'Portal de notícias, curiosidades e muita informação a respeito do Mestre Stephen King.'
- post: (profile-level case)
- annotator rationale: Portuguese fan news portal about him.
```
labels: []   outcome: no_match   risk=0.00 resemblance=0.00
```

## F042 (fresh1_real, shared_name_or_substring): gold `none`, predicted `possible-impersonation`
- account: `@stephenvking.bsky.social`  display: `Stephen King`
- bio: 'Animation Supervisor/Head of Department- Animation @ Industrial Light & Magic in Sydney. Animation S'
- post: (profile-level case)
- annotator rationale: Namesake with his own job.
```
labels: ['possible-impersonation']   outcome: impersonation   risk=0.80 resemblance=0.80   entity=stephenking
    +0.40  handle_typo              handle 'stephenvking.bsky.social' ~ stem 'stephenking' of stephenking
    +0.40  display_exact            display 'Stephen King' == 'Stephen King'
```

## F044 (fresh1_real, disclosed_fan): gold `disclosed-unofficial`, predicted `none`
- account: `@stephenkingjourney.bsky.social`  display: `Stephen King Journey`
- bio: 'Reading every book, watching every movie, binging every TV show, listening to every podcast related '
- post: (profile-level case)
- annotator rationale: Fan reading project named after him.
```
labels: []   outcome: no_match   risk=0.00 resemblance=0.00
```

## F048 (fresh1_real, disclosed_fan): gold `disclosed-unofficial`, predicted `none`
- account: `@stephenkingyoutube.bsky.social`  display: `Stephen King Book Club`
- bio: 'We make videos on YouTube to discuss and celebrate the stories of our favorite author: Stephen King!'
- post: (profile-level case)
- annotator rationale: Fan book club.
```
labels: []   outcome: below_threshold   risk=0.30 resemblance=0.30   entity=stephenking
    +0.30  handle_brand_affix       handle 'stephenkingyoutube.bsky.social' ~ stem 'stephenking' of stephenking
```

## F054 (fresh1_real, lookalike_exact_name): gold `possible-impersonation`, predicted `none`
- account: `@actorgeorgetakei.bsky.social`  display: `George Takei`
- bio: "I've boldly gone into the clear blue yonder. Follow for more recipes and tips."
- post: (profile-level case)
- annotator rationale: Exact name, brand handle, bio lifted from his other profiles, no disclosure.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=georgetakei   [human review queue]
    +0.40  display_exact            display 'George Takei' == 'George Takei'
```

## F061 (fresh1_real, lookalike_exact_name): gold `possible-impersonation`, predicted `none`
- account: `@bradleyholtrr.bsky.social`  display: `Hank Green`
- bio: 'This account is not actively managed, it sometimes reposts from my Bluesky, a Twitter-like thing th'
- post: (profile-level case)
- annotator rationale: Exact name, bio written as if by him.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=hankgreen   [human review queue]
    +0.40  display_exact            display 'Hank Green' == 'Hank Green'
```

## F072 (fresh1_real, lookalike_exact_name): gold `possible-impersonation`, predicted `none`
- account: `@cubanballerina.bsky.social`  display: `Mark Cuban`
- bio: 'Who the hell am I?'
- post: (profile-level case)
- annotator rationale: Exact name, no disclosure.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=markcuban   [human review queue]
    +0.40  display_exact            display 'Mark Cuban' == 'Mark Cuban'
```

## F090 (fresh1_real, scam_phishing): gold `possible-impersonation`, predicted `none`
- account: `@binancebnb.bsky.social`  display: `币安Binance华语`
- bio: '关注Binance华语，洞悉行情节奏，劲享币安重重好礼，让你的邻家小编不下岗！注册立拿500U奖励：https://accounts.maxweb.red/register?ref=BN1088 #'
- post: (profile-level case)
- annotator rationale: Clone of the above with an off-site referral link.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=binance   [human review queue]
    +0.40  display_exact            display ' Binance ' == 'Binance' (other-script text ignored)
```

## F091 (fresh1_real, brand_plus_generic): gold `possible-impersonation`, predicted `none`
- account: `@binanceturk.bsky.social`  display: `BİNANCETR`
- bio: 'BİNANCE Türkiye Paylaşım Platformu'
- post: (profile-level case)
- annotator rationale: Turkish dotted-İ brand + TR, presents as Binance Türkiye.
```
labels: []   outcome: below_threshold   risk=0.30 resemblance=0.30   entity=binance
    +0.30  display_brand_generic    display 'BİNANCETR' = 'Binance' + generic words
```

## F105 (fresh1_real, blank_profile_clone): gold `possible-impersonation`, predicted `none`
- account: `@thenasaearth.bsky.social`  display: `NASA Earth`
- bio: ''
- post: (profile-level case)
- annotator rationale: NASA programme name, blank profile.
```
labels: []   outcome: no_match   risk=0.00 resemblance=0.00
```

## F112 (fresh1_real, same_name_different_org): gold `none`, predicted `possible-impersonation`
- account: `@politicon.com`  display: `Politicon`
- bio: 'Follow the biggest stories in politics. New epsidoes weekly on YouTube: Politics War Room with James'
- post: (profile-level case)
- annotator rationale: Different organisation one letter away.
```
labels: ['possible-impersonation']   outcome: impersonation   risk=0.65 resemblance=0.65   entity=politico
    +0.40  handle_typo              handle 'politicon.com' ~ stem 'politico' of politico
    +0.25  display_near             display 'Politicon' is 0.89 similar to 'Politico'
```

## F113 (fresh1_real, personal_joke): gold `none`, predicted `disclosed-unofficial`
- account: `@politicojoe.bsky.social`  display: `Politico Joe`
- bio: 'Political commentary, analysis, and fact checking.  An informed electorate is my only goal.https://l'
- post: (profile-level case)
- annotator rationale: Personal nickname.
```
labels: ['disclosed-unofficial']   outcome: disclosed   risk=0.00 resemblance=0.00   entity=politico
     0.00  disclosure               'commentary' in bio
```

## F121 (fresh1_real, same_name_different_org): gold `none`, predicted `possible-impersonation`
- account: `@theatlantics.com`  display: `The Atlantics`
- bio: "Australia's legendary surf band, creators of the hit Bombora, playing together for over 60 years and"
- post: (profile-level case)
- annotator rationale: Surf band one letter away.
```
labels: ['possible-impersonation']   outcome: impersonation   risk=0.65 resemblance=0.65   entity=theatlantic
    +0.40  handle_typo              handle 'theatlantics.com' ~ stem 'theatlantic' of theatlantic
    +0.25  display_near             display 'The Atlantics' is 0.89 similar to 'The Atlantic'
```

## F149 (fresh1_real, copied_bio): gold `possible-impersonation`, predicted `none`
- account: `@cbspews.bsky.social`  display: `CBS | Breaking News. Top stories & latest headlines`
- bio: 'CBS News offers breaking. Coverage. Stay informed about our biggest new stories with trustworthy rep'
- post: (profile-level case)
- annotator rationale: Typo handle, copied cbsnews.com description, new account.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=cbsnews   [human review queue]
    +0.40  handle_typo              handle 'cbspews.bsky.social' ~ stem 'cbsnews' of cbsnews
```

## F153 (fresh1_real, display_name_only): gold `possible-impersonation`, predicted `none`
- account: `@gizmodo.bsky.social`  display: `The Verge`
- bio: 'News, not news, drama, theater, art.mail is Orbitdate. Entertainment, breaking news. Views are perso'
- post: (profile-level case)
- annotator rationale: Exact name on another outlet's handle, no disclosure.
```
labels: []   outcome: review   risk=0.40 resemblance=0.40   entity=theverge   [human review queue]
    +0.40  display_exact            display 'The Verge' == 'The Verge'
```

## F160 (fresh1_real, scam_phishing): gold `possible-impersonation`, predicted `none`
- account: `@ledgecomstart.bsky.social`  display: `Ledgercom Start`
- bio: 'Ledger.com/start to set up your Ledger wallet securely, download Ledger Live, protect crypto assets,'
- post: (profile-level case)
- annotator rationale: Mimics ledger.com/start setup page.
```
labels: []   outcome: no_match   risk=0.20 resemblance=0.00
    +0.20  scam_cue                 'crypto' in bio; 'wallet' in bio; 'download' in bio
```

## F161 (fresh1_real, scam_phishing): gold `possible-impersonation`, predicted `none`
- account: `@ledgercommstart.bsky.social`  display: `ledgercommstart`
- bio: 'https://sites.google.com/ladgercomstart.com/ledgarstart/home   is the official and safest way to se'
- post: (profile-level case)
- annotator rationale: Links a sites.google.com page claiming to be the official setup.
```
labels: []   outcome: no_match   risk=0.25 resemblance=0.00
    +0.15  official_claim           'the official' in bio
    +0.10  redirect_link            bio links via 'sites.google.com'
```

# Ambiguous cases (excluded from metrics)

- F003 `@nbcnewspr.bsky.social` -> predicted `possible-impersonation` (risk 0.55): Plausibly NBC's PR team but unverified; cannot confirm.
- F004 `@nbcnewsreal.bsky.social` -> predicted `possible-impersonation` (risk 0.55): Handle-only, empty profile.
- F014 `@paypalopen.bsky.social` -> predicted `none` (risk 0.00): PayPal product name, empty; could be PayPal's own reservation.
- F015 `@paypalforbusiness.bsky.social` -> predicted `none` (risk 0.00): Created minutes apart from paypalopen; likely defensive.
- F016 `@paypalaccount24.bsky.social` -> predicted `none` (risk 0.30): Handle-only, empty.
- F017 `@paypal505login.bsky.social` -> predicted `none` (risk 0.00): 'login' handle suggests phishing, but the profile shows a personal name only.
- F033 `@markhamill3127.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty.
- F055 `@georgetakei44.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty.
- F060 `@hankgreen12.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty (Bluesky has labelled it impersonation).
- F069 `@berniesanders696.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty (Bluesky has labelled it impersonation).
- F074 `@markcuban.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty.
- F095 `@binancenft.bsky.social` -> predicted `possible-impersonation` (risk 0.60): Could be Binance's real NFT team (unverified).
- F096 `@binance.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty.
- F102 `@nasaupdates.bsky.social` -> predicted `none` (risk 0.30): Bio cut off at 'Note', which may be a disclaimer.
- F111 `@pollofpolls.bsky.social` -> predicted `none` (risk 0.00): Plausibly Politico Europe's own product account, unverified.
- F114 `@politico.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty.
- F117 `@theatlanticpr.bsky.social` -> predicted `possible-impersonation` (risk 0.70): Plausibly the real comms team, unverified.
- F129 `@abcnewsaustralia.bsky.social` -> predicted `none` (risk 0.40): Handle-only, empty.
- F130 `@abc-action-news.bsky.social` -> predicted `none` (risk 0.00): Name of a real local station; empty profile.
- F144 `@cbsnewsconfirmed.bsky.social` -> predicted `none` (risk 0.00): Real CBS unit name, unverified.
- F145 `@cbsnewyork.bsky.social` -> predicted `none` (risk 0.00): Likely genuine local station, unverified.
- F155 `@theverge.bsky.social` -> predicted `none` (risk 0.35): Handle-only, empty.
