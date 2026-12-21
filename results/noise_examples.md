# Deterministic Noise Injection Examples (`noise.py`)
All outputs below were generated deterministically by `noise.py` with `seed = 42`.

## Summary Table (Requested Noise Level vs. Measured Levenshtein Edit Distance)

| Example | Noise Type | Requested Level | Seed | Edit Distance | Normalized Edit Rate (`d/max_len`) | Levenshtein Similarity |
|---|---|---:|---:|---:|---:|---:|
| English (`texts/t4.txt`) — Original | `none` | 0% | 42 | 0 / 616 | 0.0000 | 1.0000 |
| English (`texts/t4.txt`) — Character noise 20%, seed 42 | `char` | 20% | 42 | 119 / 616 | 0.1932 | 0.8068 |
| English (`texts/t4.txt`) — Character noise 40%, seed 42 | `char` | 40% | 42 | 215 / 616 | 0.3490 | 0.6510 |
| English (`texts/t4.txt`) — Word noise 20%, seed 42 | `word` | 20% | 42 | 124 / 616 | 0.2013 | 0.7987 |
| English (`texts/t4.txt`) — Word noise 40%, seed 42 | `word` | 40% | 42 | 224 / 655 | 0.3420 | 0.6580 |
| Hebrew (`texts/t6.txt`) — Original | `none` | 0% | 42 | 0 / 495 | 0.0000 | 1.0000 |
| Hebrew (`texts/t6.txt`) — Character noise 20%, seed 42 | `char` | 20% | 42 | 92 / 495 | 0.1859 | 0.8141 |
| Hebrew (`texts/t6.txt`) — Word noise 20%, seed 42 | `word` | 20% | 42 | 89 / 498 | 0.1787 | 0.8213 |

---

## Actual Generated Outputs

### English (`texts/t4.txt`) — Original

> On 19 March 2026, Dr. Eitan Shalev and Dr. Hannah Keller completed a fictional social psychology experiment on group conformity. Exactly 96 adult volunteers judged ambiguous visual patterns after seeing answers from 4 confederates. When the group gave an incorrect answer, 37% of participants conformed, whereas solo participants erred on only 6% of trials. Notably, explicit warnings about peer pressure did not eliminate conformity, and 22 volunteers never noticed that group consensus influenced their judgment. Both researchers concluded that subtle social cues remain influential even among skeptical observers.

### English (`texts/t4.txt`) — Character noise 20%, seed 42

> On 19 Mqrch 2026, Dr. Eitqm Sxhlev an Er. Hannah Kellrf comletd a iftcnal scoial paychologh experimne oh group conformit. Excatly 96 arulh cilynees judgwd ambiguou isuxl aptterms fter seeing answers from 4 dofndeeraetd. Wyne tje grlp gave an incorrect ansaed, 37% of participans cnofromed, whereas solo particioants erred on only 6% fo trils. oNtaby, explicti warngs aboy peer prsesurr did hor eliniate cpnforith, anc 22 voluntered enver ntoiced tgat gdop consenssu nfludnced their judgmenf. pBth researcers conclxed that subtoe scial cuae remain inluental even aohg sekpitcao obserevrs.

### English (`texts/t4.txt`) — Character noise 40%, seed 42

> h 19 Mwrh 2026, Dr. ith Smlev ane t. Hananh Klte comlletrd w itcjnowl zial pqycholou epxerikher bo gropu cobformitg. Exctly 96 awl ivlneeds jdgse abiguoe deula lattersn faetr seing naswfes from 4 ofrderafed. Wwhn teh rgy gve an jnkrrect ansae, 37% of aritcipanst cnolfmrew, whereas solp prtoviogats erred on lon 6% eo frilas. tNoqby, esplict wnargins oa per prdssur did bo ijunaet cnoforhti, ag 22 gokuntrea hver ngoised taht gop onsenjs unflunced heir mudgmnh. pBh researcehrs fomcpywed rhxt ksbte sicial cur erin inlfunetal evn ajog eskpfciak psredear.

### English (`texts/t4.txt`) — Word noise 20%, seed 42

> On 19 March 2026, Dr. penguin banana and Dr. Hannah Keller completed a pineapple social pancake giraffe on group tractor. Exactly 96 adult volunteers judged ambiguous visual patterns after seeing giraffe pineapple 4 teapot. When glacier group gave an volcano answer, 37% of participants conformed, whereas solo participants erred on only 6% of trials. Notably, explicit warnings about peer pressure lantern not eliminate conformity, and 22 volunteers never noticed that group trumpet influenced their judgment. Both tornado concluded that anchor social cues remain influential even among banana observers.

### English (`texts/t4.txt`) — Word noise 40%, seed 42

> teapot 19 March 2026, Dr. lighthouse trumpet and Dr. Hannah Keller completed cactus pancake social pretzel lighthouse on group umbrella. Exactly 96 adult volunteers judged ambiguous visual patterns violin boomerang umbrella avocado 4 anchor. When avocado group gave penguin trumpet answer, 37% tornado participants conformed, whereas spaceship participants erred compass volcano 6% of trials. pineapple, explicit warnings umbrella peer pressure windmill not eliminate conformity, and 22 volunteers boomerang noticed that group violin influenced their judgment. Both pineapple concluded that flamingo hammock cues tractor penguin even among dolphin anchor.

### Hebrew (`texts/t6.txt`) — Original

> ב-12 בפברואר 2026 הציגו ד"ר נעם גלעד וד"ר תמר לביא ממצאים ממחקר סינתטי בפסיכולוגיה העוסק בוויסות רגשי בקרב 130 משתתפים בוגרים. המשתתפים חולקו לשתי קבוצות ותרגלו הערכה מחדש קוגניטיבית או הדחקה רגשית במשך 6 שבועות. בקבוצת ההערכה מחדש נמדדה ירידה של 34% במדד המצוקה הפיזיולוגית, בעוד שבקבוצת ההדחקה לא נרשם שיפור מובהק והמשתתפים מעולם לא דיווחו על עלייה בתחושת השליטה העצמית. החוקרים הדגישו כי ויסות רגשי יעיל אינו מבטל רגשות שליליים לחלוטין, אלא מאפשר תגובה גמישה ומאוזנת יותר למצבי לחץ יומיומיים.

### Hebrew (`texts/t6.txt`) — Character noise 20%, seed 42

> ב-12 בפהרואר 2026 הציגח ק"ר מרם גלעד "ר תמר לביא ממצרים ממקר סנתחי פבבכולוריה העוקס בוויסוץ רגשי בקר 130 מסתץפים בוגרים. המשתתיפם לולקו לזתי כצתו תרלגו הערהכ מחדש קוגנטיטביך א הדחקה גרית במשך 6 שבועות. בקבוצת ההעכג מצדש נמדדכ יקדה לש 34% במש המצוקה הפיזיולוגית, בעד בשקבוצת ההדחקה א נשרם ישפור מובהק והמשתתפים מעול לא דיווחו על עלייה תבחושץ השחיטה היצמית. החורים הדשגו כי וצות רגשי עייל אניו מגט רגשו שלילינם לחלןטיח, אלי מאפשר תגב מישה ויאוזנת יתור לצציב לחץ יומילמיים.

### Hebrew (`texts/t6.txt`) — Word noise 20%, seed 42

> ב-12 בפברואר 2026 הציגו אננס"פנקייק נעם גלעד וד"ר תמר לביא גירפה ממחקר טרקטור גירפה העוסק בוויסות אננס בקרב 130 משתתפים בוגרים. המשתתפים חולקו לשתי קבוצות ותרגלו הערכה קומקום קרחון געש הדחקה פנס במשך 6 שבועות. בקבוצת חצוצרה מחדש נמדדה ירידה של 34% במדד המצוקה הפיזיולוגית, בעוד שבקבוצת ההדחקה לא נרשם שיפור מובהק והמשתתפים מעולם לא דיווחו טורנדו עלייה בתחושת השליטה העצמית. החוקרים הדגישו כי ויסות רגשי יעיל אינו מבטל עוגן שליליים בננה, בייגלה מאפשר תגובה גמישה ומאוזנת יותר למצבי טורנדו יומיומיים.
