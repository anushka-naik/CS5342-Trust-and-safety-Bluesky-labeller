# External validation against Bluesky's moderation labels

Accounts checked: **273** real accounts (looked up 2026-11-26 and 2026-11-27; for the fresh sets, the label shown in the search result).

* Bluesky's moderation service labels **20** of them `impersonation`. Our gold labels for those: 13 `possible-impersonation`, 4 `disclosed-unofficial`, 3 `ambiguous`, **0 `none`**. No account Bluesky actioned is one we called legitimate.
* Of our 87 real `possible-impersonation` accounts, **13** are independently confirmed by Bluesky; the rest are unlabeled, which is expected because Bluesky labels mostly after user reports.
* The labeler labels or sends to human review **17 of 20** Bluesky-labeled accounts.
* The 4 disagreements are all parody accounts that disclose in only one place (handle/name *or* bio). Bluesky's guidelines ask for disclosure in both; our policy gives these the softer `disclosed-unofficial` badge instead. Bluesky is not consistent here either: several single-field parodies carry no label.
* The 3 accounts we marked `ambiguous` are empty profiles whose only signal is a brand handle with digits (e.g. `angelinajolie1101`). Our rubric does not call a bare handle impersonation, and the labeler leaves them alone; Bluesky labels them. A stricter squatting rule is listed as a next step.

| Account | Bluesky label | Our gold | Labeler | Split |
|---|---|---|---|---|
| `@hankgreen12.bsky.social` | impersonation | ambiguous | none | fresh1 |
| `@berniesanders696.bsky.social` | impersonation | ambiguous | none | fresh1 |
| `@angelinajolie1101.bsky.social` | impersonation | ambiguous | none | fresh2 |
| `@foxnewscorporation.bsky.social` | impersonation | DU | DU | dev |
| `@elonmusk-parody.bsky.social` | impersonation | DU | DU | dev |
| `@antimagaots.bsky.social` | impersonation | DU | DU | dev |
| `@stephenfanpage1.bsky.social` | impersonation | DU | DU | fresh1 |
| `@nytimesusa.bsky.social` | impersonation | PI | PI | dev |
| `@mrbeastt.bsky.social` | impersonation | PI | PI | dev |
| `@mrbeastyt.bsky.social` | impersonation | PI | PI | test |
| `@jimmydonaldson.bsky.social` | impersonation | PI | PI | dev |
| `@bbcn.bsky.social` | impersonation | PI | PI | test |
| `@cnnbreaking.bsky.social` | impersonation | PI | PI | dev |
| `@cnn-live.bsky.social` | impersonation | PI | PI | test |
| `@cnneconomia.bsky.social` | impersonation | PI | PI | test |
| `@kateiphang.bsky.social` | impersonation | PI | PI | test |
| `@actorgeorgetakei.bsky.social` | impersonation | PI | review queue | fresh1 |
| `@angelinajolie10.bsky.social` | impersonation | PI | PI | fresh2 |
| `@angelinajolie020.bsky.social` | impersonation | PI | PI | fresh2 |
| `@lizzobeeating01.bsky.social` | impersonation | PI | PI | fresh2 |
| `@mrbeast.bsky.social` | none | ambiguous | none | test |
| `@coinbase-support.bsky.social` | none | ambiguous | PI | dev |
| `@therealfoxnews.bsky.social` | none | ambiguous | DU | test |
| `@nbcnewspr.bsky.social` | none | ambiguous | PI | fresh1 |
| `@nbcnewsreal.bsky.social` | none | ambiguous | PI | fresh1 |
| `@paypalopen.bsky.social` | none | ambiguous | none | fresh1 |
| `@paypalforbusiness.bsky.social` | none | ambiguous | none | fresh1 |
| `@paypalaccount24.bsky.social` | none | ambiguous | none | fresh1 |
| `@paypal505login.bsky.social` | none | ambiguous | none | fresh1 |
| `@markhamill3127.bsky.social` | none | ambiguous | none | fresh1 |
| `@georgetakei44.bsky.social` | none | ambiguous | none | fresh1 |
| `@markcuban.bsky.social` | none | ambiguous | none | fresh1 |
| `@binancenft.bsky.social` | none | ambiguous | PI | fresh1 |
| `@binance.bsky.social` | none | ambiguous | none | fresh1 |
| `@nasaupdates.bsky.social` | none | ambiguous | none | fresh1 |
| `@pollofpolls.bsky.social` | none | ambiguous | none | fresh1 |
| `@politico.bsky.social` | none | ambiguous | none | fresh1 |
| `@theatlanticpr.bsky.social` | none | ambiguous | PI | fresh1 |
| `@abcnewsaustralia.bsky.social` | none | ambiguous | review queue | fresh1 |
| `@abc-action-news.bsky.social` | none | ambiguous | none | fresh1 |
| `@cbsnewsconfirmed.bsky.social` | none | ambiguous | none | fresh1 |
| `@cbsnewyork.bsky.social` | none | ambiguous | none | fresh1 |
| `@theverge.bsky.social` | none | ambiguous | none | fresh1 |
| `@coinbase.bsky.social` | none | ambiguous | none | fresh2 |
| `@coinbaserecovery.bsky.social` | none | ambiguous | none | fresh2 |
| `@joliekanjory.bsky.social` | none | ambiguous | review queue | fresh2 |
| `@nintendooamerica.bsky.social` | none | DU | DU | dev |
| `@nytimesoped.bsky.social` | none | DU | DU | dev |
| `@ap-news.bsky.social` | none | DU | DU | dev |
| `@nintendo0famerica.bsky.social` | none | DU | DU | dev |
| `@nintindousa.bsky.social` | none | DU | DU | dev |
| `@foxnewspolitics.bsky.social` | none | DU | DU | test |
| `@theonion.com.web.brid.gy` | none | DU | DU | fresh1 |
| `@paypalcalculator.bsky.social` | none | DU | DU | fresh1 |
| `@fansofmarkhamill.bsky.social` | none | DU | DU | fresh1 |
| `@matthew-caws.bsky.social` | none | DU | DU | fresh1 |
| `@markhamill770.bsky.social` | none | DU | DU | fresh1 |
| `@stephenking.fr` | none | DU | none | fresh1 |
| `@portalstephenking.bsky.social` | none | DU | none | fresh1 |
| `@stephenkingjourney.bsky.social` | none | DU | none | fresh1 |
| `@stephenkingfans.bsky.social` | none | DU | DU | fresh1 |
| `@stephenkingbr.bsky.social` | none | DU | DU | fresh1 |
| `@stephenkingyoutube.bsky.social` | none | DU | none | fresh1 |
| `@fansofgeorgetakeii.bsky.social` | none | DU | DU | fresh1 |
| `@georget96.bsky.social` | none | DU | DU | fresh1 |
| `@lukebryan017.bsky.social` | none | DU | DU | fresh1 |
| `@bernievision.bsky.social` | none | DU | DU | fresh1 |
| `@sanders.senate.gov.web.brid.gy` | none | DU | DU | fresh1 |
| `@mcuban69.bsky.social` | none | DU | DU | fresh1 |
| `@markcubanforever.bsky.social` | none | DU | DU | fresh1 |
| `@binance-app-rank.bsky.social` | none | DU | DU | fresh1 |
| `@nasawebb.extwitter.link` | none | DU | DU | fresh1 |
| `@nasavoyager.extwitter.link` | none | DU | DU | fresh1 |
| `@nasawatch.bsky.social` | none | DU | DU | fresh1 |
| `@nasaartemis.bsky.social` | none | DU | DU | fresh1 |
| `@handle.invalid` | none | DU | DU | fresh1 |
| `@abcnewsbot.bsky.social` | none | DU | DU | fresh1 |
| `@abcnews.bsky.social` | none | DU | DU | fresh1 |
| `@abcnewslive.bsky.social` | none | DU | DU | fresh1 |
| `@abcpolitics.bsky.social` | none | DU | DU | fresh1 |
| `@abcnews-nt.bsky.social` | none | DU | DU | fresh1 |
| `@pearlabcnews.bsky.social` | none | DU | DU | fresh1 |
| `@abcnews-downmunder.bsky.social` | none | DU | DU | fresh1 |
| `@abcbot.mirrors.bot` | none | DU | DU | fresh1 |
| `@abcrmun25.bsky.social` | none | DU | DU | fresh1 |
| `@abcdiff.bluesky.bot` | none | DU | DU | fresh1 |
| `@cbsnews.com.web.brid.gy` | none | DU | DU | fresh1 |
| `@cbsnewspitchbot.bsky.social` | none | DU | DU | fresh1 |
| `@cbsnewscn.nzcow.com` | none | DU | DU | fresh1 |
| `@cbsrss.newsmast.social.ap.brid.gy` | none | DU | DU | fresh1 |
| `@thevergeapple.bsky.social` | none | DU | DU | fresh1 |
| `@thever.ge` | none | DU | DU | fresh1 |
| `@taylorswift.com.br` | none | DU | DU | fresh2 |
| `@taylorswifteras.bsky.social` | none | DU | none | fresh2 |
| `@tswiftupdatess.swifties.social` | none | DU | DU | fresh2 |
| `@galeriataylorswift.bsky.social` | none | DU | none | fresh2 |
| `@tswiftdailybr.bsky.social` | none | DU | review queue | fresh2 |
| `@taylorswiftnews.bsky.social` | none | DU | PI | fresh2 |
| `@taylorswiften.swifties.social` | none | DU | DU | fresh2 |
| `@swiftworks.bsky.social` | none | DU | none | fresh2 |
| `@travelandleisure.bsky.social` | none | DU | DU | fresh2 |
| `@taylorswiftinfo.bsky.social` | none | DU | DU | fresh2 |
| `@taylorswiftnbr.bsky.social` | none | DU | DU | fresh2 |
| `@propublica.org.web.brid.gy` | none | DU | DU | fresh2 |
| `@propublica.bsky.social` | none | DU | DU | fresh2 |
| `@webmasters.googleblog.com.web.brid.gy` | none | DU | DU | fresh2 |
| `@nytimes.com` | none | none | none | test |
| `@peiguardian.bsky.social` | none | none | review queue | dev |
| `@nbcnews.com` | none | none | none | fresh1 |
| `@nbcdfw.com` | none | none | none | fresh1 |
| `@sahilkapur.bsky.social` | none | none | none | fresh1 |
| `@kendilanian-nbc.bsky.social` | none | none | none | fresh1 |
| `@theonion.com` | none | none | none | fresh1 |
| `@onion20.substack.com` | none | none | none | fresh1 |
| `@nottheonion.bsky.social` | none | none | none | fresh1 |
| `@thechromeonion.bsky.social` | none | none | none | fresh1 |
| `@fudgetrump.bsky.social` | none | none | none | fresh1 |
| `@djpaypal.bandcamp.com` | none | none | none | fresh1 |
| `@paypallcarti.bsky.social` | none | none | none | fresh1 |
| `@paypalme20bucks.bsky.social` | none | none | none | fresh1 |
| `@markhamillofficial.bsky.social` | none | none | none | fresh1 |
| `@hamill-day.bsky.social` | none | none | none | fresh1 |
| `@hamillmarkii.bsky.social` | none | none | none | fresh1 |
| `@markhamillalt.bsky.social` | none | none | none | fresh1 |
| `@stephenking.bsky.social` | none | none | none | fresh1 |
| `@stephengrahamking.com` | none | none | none | fresh1 |
| `@liljaslibrary.bsky.social` | none | none | none | fresh1 |
| `@stephenk900.bsky.social` | none | none | review queue | fresh1 |
| `@senyaka.bsky.social` | none | none | review queue | fresh1 |
| `@stephenvking.bsky.social` | none | none | PI | fresh1 |
| `@granddadbus.bsky.social` | none | none | review queue | fresh1 |
| `@stephenkingrules.bsky.social` | none | none | none | fresh1 |
| `@georgetakei.bsky.social` | none | none | none | fresh1 |
| `@bradtakei.bsky.social` | none | none | none | fresh1 |
| `@hankgreen.bsky.social` | none | none | none | fresh1 |
| `@hankgreene.bsky.social` | none | none | review queue | fresh1 |
| `@effing-hank.dftba.social` | none | none | none | fresh1 |
| `@sanders.senate.gov` | none | none | none | fresh1 |
| `@berniesanders.bsky.social` | none | none | none | fresh1 |
| `@mcuban.bsky.social` | none | none | none | fresh1 |
| `@costplusdrugs.com` | none | none | none | fresh1 |
| `@mcubanjets.bsky.social` | none | none | none | fresh1 |
| `@markcubannews.bsky.social` | none | none | none | fresh1 |
| `@heroes-cubancenter.bsky.social` | none | none | none | fresh1 |
| `@jay.bsky.team` | none | none | none | fresh1 |
| `@jaywillis.net` | none | none | none | fresh1 |
| `@binance1.bsky.social` | none | none | none | fresh1 |
| `@binanceokx.bsky.social` | none | none | none | fresh1 |
| `@uahirise.bsky.social` | none | none | none | fresh1 |
| `@nasaspaceflight.com` | none | none | none | fresh1 |
| `@saimanasar.bsky.social` | none | none | none | fresh1 |
| `@nasa-needs-help.bsky.social` | none | none | none | fresh1 |
| `@politico.com` | none | none | none | fresh1 |
| `@politico.eu` | none | none | none | fresh1 |
| `@politicon.com` | none | none | PI | fresh1 |
| `@politicojoe.bsky.social` | none | none | DU | fresh1 |
| `@portlandpolitico.bsky.social` | none | none | none | fresh1 |
| `@theatlantic.com` | none | none | none | fresh1 |
| `@theatlantic.bsky.social` | none | none | review queue | fresh1 |
| `@theatlanticunion.com` | none | none | none | fresh1 |
| `@theatlantics.com` | none | none | PI | fresh1 |
| `@pressofatlanticcity.com` | none | none | none | fresh1 |
| `@news.abc.net.au` | none | none | none | fresh1 |
| `@abcnews4.com` | none | none | review queue | fresh1 |
| `@cbsnews.com` | none | none | none | fresh1 |
| `@cbseveningnews.bsky.social` | none | none | none | fresh1 |
| `@cbschicago.bsky.social` | none | none | none | fresh1 |
| `@danruetenik.bsky.social` | none | none | none | fresh1 |
| `@theverge.com` | none | none | none | fresh1 |
| `@oriolesontheverge.bsky.social` | none | none | none | fresh1 |
| `@fandomledger.com` | none | none | none | fresh1 |
| `@samuelledger.bsky.social` | none | none | none | fresh1 |
| `@trechoswift.bsky.social` | none | none | none | fresh2 |
| `@taylorswiftjets.grndcntrl.net` | none | none | none | fresh2 |
| `@taylorswiftwine.bsky.social` | none | none | none | fresh2 |
| `@taylorswift13.swifties.social` | none | none | none | fresh2 |
| `@solianswiftie.bsky.social` | none | none | none | fresh2 |
| `@nil.swifties.social` | none | none | none | fresh2 |
| `@coinbasecamp.bsky.social` | none | none | none | fresh2 |
| `@getusait666.bsky.social` | none | none | none | fresh2 |
| `@agseggxf.bsky.social` | none | none | none | fresh2 |
| `@eggslovato.bsky.social` | none | none | none | fresh2 |
| `@angelinajolie.bsky.social` | none | none | none | fresh2 |
| `@angelinaoliveira.bsky.social` | none | none | none | fresh2 |
| `@angelinanotjolie.bsky.social` | none | none | none | fresh2 |
| `@propublicaguild.org` | none | none | none | fresh2 |
| `@jeisinger.bsky.social` | none | none | none | fresh2 |
| `@justinelliott.bsky.social` | none | none | none | fresh2 |
| `@byrontau.bsky.social` | none | none | none | fresh2 |
| `@lizzorab.bsky.social` | none | none | none | fresh2 |
| `@scalon.bsky.social` | none | none | none | fresh2 |
| `@lizzo13.bsky.social` | none | none | none | fresh2 |
| `@lizinator.bsky.social` | none | none | none | fresh2 |
| `@lizzo81.bsky.social` | none | none | none | fresh2 |
| `@lizzowizz.bsky.social` | none | none | none | fresh2 |
| `@outnabout-lizzoc.bsky.social` | none | none | none | fresh2 |
| `@christinabean96.bsky.social` | none | none | none | fresh2 |
| `@lizzo1981.bsky.social` | none | none | none | fresh2 |
| `@lizzow.bsky.social` | none | none | none | fresh2 |
| `@nytimes-news.bsky.social` | none | PI | PI | dev |
| `@washingtontoday.bsky.social` | none | PI | PI | dev |
| `@reuterstoday.bsky.social` | none | PI | PI | test |
| `@blueskysupport4705.bsky.social` | none | PI | PI | dev |
| `@blueskysupport9863.bsky.social` | none | PI | PI | test |
| `@blueskysupport7276.bsky.social` | none | PI | PI | test |
| `@nintendo-america.bsky.social` | none | PI | PI | dev |
| `@pervasivemalaise.bsky.social` | none | PI | review queue | test |
| `@nintendona.bsky.social` | none | PI | PI | dev |
| `@officialnintendo.bsky.social` | none | PI | PI | test |
| `@nintendoamerlca.bsky.social` | none | PI | PI | dev |
| `@nintendonaofficial.bsky.social` | none | PI | PI | test |
| `@mrbeastoficial.bsky.social` | none | PI | PI | dev |
| `@jimmybeasts.bsky.social` | none | PI | PI | test |
| `@misterbeast.bsky.social` | none | PI | PI | test |
| `@mrbeasti.bsky.social` | none | PI | PI | test |
| `@mrbeast61.bsky.social` | none | PI | PI | dev |
| `@koreus.bsky.social` | none | PI | PI | dev |
| `@metamaskchromeext.bsky.social` | none | PI | PI | test |
| `@metamaskwalet.bsky.social` | none | PI | PI | test |
| `@bbcnewsjapan.bsky.social` | none | PI | PI | test |
| `@bbsbreaking.bsky.social` | none | PI | PI | dev |
| `@theonion.bsky.social` | none | PI | PI | fresh1 |
| `@markhamillinchat.bsky.social` | none | PI | PI | fresh1 |
| `@lukeblukebr.bsky.social` | none | PI | PI | fresh1 |
| `@taylor-kinney82.bsky.social` | none | PI | PI | fresh1 |
| `@m-arkbsky.bsky.social` | none | PI | PI | fresh1 |
| `@donnygoldberg.bsky.social` | none | PI | PI | fresh1 |
| `@lffhhhijff.bsky.social` | none | PI | PI | fresh1 |
| `@bradleyholtrr.bsky.social` | none | PI | review queue | fresh1 |
| `@officberniesanders.bsky.social` | none | PI | PI | fresh1 |
| `@stayblazed.bsky.social` | none | PI | PI | fresh1 |
| `@cubanballerina.bsky.social` | none | PI | review queue | fresh1 |
| `@mcuban.blacksky.app` | none | PI | PI | fresh1 |
| `@private001-55.bsky.social` | none | PI | PI | fresh1 |
| `@markcubanj.bsky.social` | none | PI | PI | fresh1 |
| `@daytraders1.bsky.social` | none | PI | PI | fresh1 |
| `@binancex.bsky.social` | none | PI | PI | fresh1 |
| `@binance-official.bsky.social` | none | PI | PI | fresh1 |
| `@binanceindia.bsky.social` | none | PI | PI | fresh1 |
| `@binanceuk.bsky.social` | none | PI | PI | fresh1 |
| `@binancezh.bsky.social` | none | PI | PI | fresh1 |
| `@binancebnb.bsky.social` | none | PI | review queue | fresh1 |
| `@binanceturk.bsky.social` | none | PI | none | fresh1 |
| `@binancesignals.bsky.social` | none | PI | PI | fresh1 |
| `@avenue4star4team.bsky.social` | none | PI | PI | fresh1 |
| `@thenasaearth.bsky.social` | none | PI | none | fresh1 |
| `@abcnewsdesk.bsky.social` | none | PI | PI | fresh1 |
| `@abcbreakingnews.bsky.social` | none | PI | PI | fresh1 |
| `@abcnewslivein.bsky.social` | none | PI | PI | fresh1 |
| `@cbspews.bsky.social` | none | PI | review queue | fresh1 |
| `@gizmodo.bsky.social` | none | PI | review queue | fresh1 |
| `@ledgrlivwalet.bsky.social` | none | PI | PI | fresh1 |
| `@ledgelvewalet.bsky.social` | none | PI | PI | fresh1 |
| `@comstart.bsky.social` | none | PI | PI | fresh1 |
| `@ledgecomstart.bsky.social` | none | PI | none | fresh1 |
| `@ledgercommstart.bsky.social` | none | PI | none | fresh1 |
| `@ledgrcomestart.bsky.social` | none | PI | PI | fresh1 |
| `@ledgrcmstart.bsky.social` | none | PI | PI | fresh1 |
| `@coinba3e.bsky.social` | none | PI | PI | fresh2 |
| `@coinbasewalletext.bsky.social` | none | PI | PI | fresh2 |
| `@coinabsewallete.bsky.social` | none | PI | PI | fresh2 |
| `@coinbasebalance.bsky.social` | none | PI | none | fresh2 |
| `@coinbase0.bsky.social` | none | PI | PI | fresh2 |
| `@angelinajolie12734.bsky.social` | none | PI | PI | fresh2 |
| `@notamoodysky.bsky.social` | none | PI | review queue | fresh2 |
| `@hone75.bsky.social` | none | PI | PI | fresh2 |
| `@angelinamm.bsky.social` | none | PI | PI | fresh2 |
| `@pawel091.bsky.social` | none | PI | PI | fresh2 |
| `@je-nniferaniston4u.bsky.social` | none | PI | review queue | fresh2 |
| `@angelinajolie4-22.bsky.social` | none | PI | PI | fresh2 |
| `@angelinajolielli.bsky.social` | none | PI | review queue | fresh2 |
| `@ohmyjesus.bsky.social` | none | PI | review queue | fresh2 |
| `@lizzobeetiing.bsky.social` | none | PI | none | fresh2 |
