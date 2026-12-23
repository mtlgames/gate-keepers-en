# Glossary - Gate Keepers

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`tools/batches.py check` reads the tables: every form in the JP column (parted by `/`) needs one of the EN forms.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (-san, -kun, -chan, -sama), also after titles where the Japanese has them (隊長さん = Captain-san). Name order: Western, given name first.
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons.
- Credits: English.
- Register / flavour: 1969 Japan, a hot-blooded comedy adventure that turns dark. Period slang becomes English slang of the sixties (groovy, far out, outta sight), never slang newer than that. Sound effects: `*Slam!*`.
- Abbreviations: full names and terms everywhere; prefer engine changes over shortening.

## Style rules
- 「」 for speech or a term -> "...", inside them '...'. ・・・ and …… -> ..., at most three dots at a time (long silences of dots alone: `...`). ！？ -> !? (never ?!). （） -> (...) for thoughts. ー or ～ drawn out -> repeated letters ("Heyyy"). Full-width letters and digits -> plain ones. Dash: `--`.
- Years and dates: Western only ("1969"); where the Japanese gives 昭和４４年（１９６９年), write the Western year once. Metres, kilometres, kilograms stay metric. Numbers in digits from 10 up, or where the Japanese counts something exactly.
- `[family]`, `[given]` are the player's name (five letters or fewer). JP `[family]くん` = `[family]-kun`. Never rebuild the name in letters, except where the Japanese writes 浮矢 or 瞬 itself.
- Voices: docs/style-reference.md. Plot: docs/synopsis.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 浮矢 | Ukiya / [family] | - | default family name of the player | - |
| 瞬 | Shun / [given] | - | default given name | - |
| 生沢 | Ikusawa | - | - | Ikuzawa |
| ルリ子 | Ruriko | - | - | - |
| ルリっぺ | Rurippe | - | Shun's nickname for her; a clue to their childhood, always this spelling | Ruri-ppe, Rurippé |
| 近衛 | Konoe | - | - | Konoye |
| かおる | Kaoru | - | - | - |
| 防人 | Sakimori | - | the word is also an old "border guard" | - |
| 操ちゃん / 操さん | Misao | - | 操る is a verb: to control | - |
| 朝霧 | Asagiri | - | - | - |
| 麗子 | Reiko | - | - | - |
| ジュン | June | - | June Thunders (D17) | Jun, Sanders |
| サンダース | Thunders | - | - | Sanders |
| フェイ | Fei | - | - | Fay |
| 北条 | Hojo | - | - | Houjou |
| 雪乃 | Yukino | - | Fei calls her ユッキー = Yukky | - |
| フランシーヌ | Francine | - | - | Francoise |
| ジョニー | Johnny | - | June's fiance, killed in Vietnam | - |
| 影山 | Kageyama | - | - | - |
| 零士 | Reiji | - | - | - |
| 司令 | Commander | - | also the school's principal | - |
| 司令代理 | Acting Commander | - | the Secretary, late in the story | - |
| 落合 | Ochiai | - | Keiko Ochiai, the Secretary | - |
| 恵子 | Keiko | - | - | - |
| 秘書さん | Secretary-san | - | - | - |
| メガネ | Specs / glasses | - | the boy with the glasses; glasses for the object | Megane |
| 悪魔伯爵 | Count Akuma | - | - | Baron |
| 機械将軍 | Kaiser Kikai | - | D17 | Machine General |
| 幽霊少女 | Ghost Girl | - | - | - |
| マリアンヌ | Marianne | - | princess, Francine's double | - |
| ヒサメ | Hisame | - | Yukino's stoat, also a technique | - |
| 地獄パンツァ | Hell Panzer | - | Kaiser Kikai's last form | - |
| サタンガンマ | Satan Gamma | - | Count Akuma's last form | - |
| 光子脳 | Photon Brain | - | 結晶光子脳: the living moon rock; "crystal Photon Brain" where there is room | - |
| アリュマージュ | Allumage | - | Francine Allumage | - |
| 空中母艦 | airborne carrier | flying aircraft carrier | - | - |
| 国立科学博物館 | National Science Museum | - | - | - |
| 国立競技場 | National Stadium / Main Stadium | - | Main Stadium: only the map plate, for its width | - |
| 万葉集 | Man'yoshu | - | - | - |
| 週番 | class duty | - | - | - |
| 洗脳ビールス | brainwashing virus | - | - | - |
| ニュータウン | New Town | - | デーモンタウン = Demon Town | - |
| サンジェルマン | Saint-Germain | - | - | - |
| 宇宙魔人 | Space Fiend | - | - | - |
| 日本グランプリ | Japan Grand Prix | - | - | - |
| 諜報部 | Intelligence / intelligence division | - | A.E.G.I.S. Intelligence | - |
| 隊長以下３名 | the Captain's team of three | - | - | - |
| 凰妃玲 | Feng Feiling | Feiling Feng | the Chinese order stays, as she says it herself | - |
| 大熊猫 | big bear-cat | giant panda | Fei's word, which Shun doesn't know; パンダ is panda | - |
| 大熊猫さん | Mr. Big Bear-Cat | - | Fei calls animals "Mr." (Mr. Panda, Mr. Dog); 動物さん in general is just "animals" | - |
| 日焼け | tan / tanned | sunburn, sunburned | Kaoru, from training outdoors | - |
| アームストロング船長 | Commander Armstrong | Captain Armstrong | - | - |
| 契約者 | pact-holder | contractor | the prophecy about the Gates | - |
| 殺人電波 | killer radio wave / killer wave | - | - | - |
| 悪魔軍団 | Demon Corps | - | - | - |
| 上海支部 | Shanghai Branch | - | - | - |
| 補習授業 | make-up class | - | - | - |
| 職員室 | staff room / Staff Room | faculty office, faculty room, teachers' room | as on the school map | - |
| 氷雪の門 | Portal of Ice and Snow | - | Yukino's own old word for her Gate | - |
| 大雪山監視所 | Daisetsuzan observation post | - | - | - |
| 幹部 | executive / Executive | - | one of the Invaders' four executives | - |
| 水爆 | H-bomb | - | - | - |
| クソ虫 | maggot | - | Kageyama's insult | - |
| 杏仁豆腐 | annin tofu | - | almond jelly | - |
| ウサ次郎 | Usajiro | - | Reiko's rabbit puppet | - |
| ウサ子 | Usako | - | Reiko's rabbit puppet | - |

## Forms of address
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| タイチョさん | Cap'n-san | - | Fei only | - |
| 隊長 | Captain | - | captain of the Gate Keepers; never "Commander", who is 司令 | - |
| 先輩 | Senpai | - | capital S; 生沢先輩 = Ikusawa-senpai | Sempai |
| しぇんぱい / しぇんぱーい | Shenpai / Shenpaaai / Shenpaai | - | Specs' lisp | - |
| リーダー | Leader | - | Francine only | - |
| お兄ちゃん | Big Brother / big brother | - | Fei to Shun when she forgets herself | - |

## Places and organisations
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 極東支部 | Far East Branch | - | W | Far Eastern |
| 北米支部 | North American Branch | - | - | - |
| 盾神 | Tategami | - | 盾神高校 = Tategami High; the characters say "shield god", as Aegis | - |
| 司令室 | Command Post | - | the room, also on the map | Command Room |
| 保健室 | infirmary / Infirmary | - | - | - |
| 特別コース | Special Course / special course | - | cover for the overseas girls' class | - |
| 特別委員 | special committee / Special Committee | - | code word in the school's announcements | - |
| 補給部隊 | Supply Unit / supply unit | - | Specs' unit | - |
| 大雪山 | Daisetsuzan | - | mountains in Hokkaido | - |
| 霞ヶ関ビル | Kasumigaseki Building / Kasumigaseki | - | Japan's first skyscraper; without "Building" only on the map | - |
| 府中 | Fuchu | - | - | - |
| 羽田 | Haneda | - | - | - |
| 明神礁 | Myojin Reef | - | - | - |
| 首都高 / 首都高速 | Metropolitan Expressway / Expressway / expressway | - | - | - |
| 東名高速 / 東名 | Tomei | - | Tomei Expressway | - |
| 万博 / 万国博覧会 | Expo | - | Expo '70, World Expo | - |
| シンボルタワー | Symbol Tower | - | - | - |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ゲートキーパーズ | Gate Keepers / Gate Keeper | - | Official title; two words | Gatekeepers |
| ゲートキーパー | Gate Keeper | - | W | Gatekeeper |
| イージス | A.E.G.I.S. | - | 地球防衛機構 = the Earth Defense Organization | Aegis, AEGIS |
| インベーダー | Invader | - | W | - |
| ゲートロボ | Gate Robo | - | W | Gate Robot |
| 疾風のゲート | Gate of Gales | - | W | Gate of Wind |
| 生命のゲート | Gate of Life | - | W | - |
| 迫撃のゲート | Gate of Close Combat | - | W | - |
| 鉄壁のゲート | Gate of Walls | - | W | Gate of Steel |
| 幻惑のゲート | Gate of Illusion | - | W | Illusions |
| 電光のゲート | Gate of Lightning | - | W | - |
| 百獣のゲート | Gate of a Hundred Animals | - | W | - |
| 氷雪のゲート | Gate of Ice and Snow | - | W | - |
| 爆熱のゲート | Gate of Heat and Explosion | - | W | - |
| 漆黒のゲート | Jet-Black Gate | - | Kageyama's | - |
| 時空のゲート | Gate of Space-Time | - | the Commander's | - |
| ゲート技 | Gate Skill | - | - | Gate Technique |
| 通常攻撃 | Attack / attack | - | the command and what it does | - |
| 救急箱 | aid kit / Aid Kit | - | white: heals, yellow: cures | - |
| プラズマストーン | Plasma Stone | - | - | - |
| 経験値 | experience / Experience / EXP | - | - | - |
| 地球防衛 | Earth defense / defend the Earth / Earth Defense / defending the Earth / defense of the Earth / Earth's defense / defends the Earth / defended the Earth | - | 地球防衛開始 = "Commence Earth defense!" | - |
| 地球防衛体操服 | Earth Defense Gym Suit / Earth Defense gym suit | - | battle gear that looks like gym clothes | - |
| 第一段階 | First Stage / first stage | - | - | - |
| 第二段階 | Second Stage / second stage | - | second-stage Gate Keeper: summons a robo | - |
| 第三段階 | Third Stage / third stage | - | - | - |
| 月の石 | moon rock / Moon Rock | - | - | Moon Stone |
| 月のかけら | Moon Fragment | - | Princess Marianne's pendant | - |
| 暗黒の塔 | Dark Tower | - | - | Black Tower |
| ハイル・ベーダー | Heil Invader | - | the Invaders' salute | - |
| エロイムエッサイム | Eloim Essaim | - | Count Akuma's incantation | - |
| バッジシステム | BADGE System | - | - | - |
| アポロ | Apollo | - | - | - |
| トヨタスポーツ | Toyota Sports | - | Toyota Sports 800, the hero's car | - |
| プラズマ | Plasma / plasma | - | - | - |

## Enemies (names on plates in battle; the same in talk)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ブラックマン | Man in Black / Men in Black | - | suits, hats and dark glasses | Black Man |
| エージェント | Agent / agent | - | - | - |
| 殺人ＵＦＯ | Killer UFO | - | - | - |
| 切断マシン | Cutter Machine | - | - | - |
| 兵隊マシン | Troop Machine | - | - | - |
| 地獄スピッツ | Hell Spitz | - | - | - |
| 悪魔フライ | Devil Fl | - | Devil Fly, Devil Flies | - |
| 毒ハエ男 | Poison Fly M | - | Poison Fly Man, Men | - |
| 神風バード | Kamikaze Bird | - | - | - |
| ロケット人間 | Rocket M | - | Rocket Man, Rocket Men | - |
| コンコルダー | Concorder | - | - | - |
| 魔神パンダー / パンダー | Pander | - | Demon Pander | - |
| 新幹線ロボ | Bullet Robo | - | - | Shinkansen Robo |
| 漆黒のロボ | Jet-Black Robo | - | - | - |
| 機怪兵 | Mecha-Fiend | - | - | - |
| 親衛隊 | Elite Guard | - | - | - |

## Songs and names in pictures (a list, not a table: 太陽 and the like are ordinary words elsewhere)
- Songs: 永遠の少年 = Eternal Boy; 恋のＶｏｌｔａｇｅ・∞ = Love Voltage ∞ (in the roll "- Infinity"); 晩秋のトルストイ = Tolstoy in Late Autumn; 恋は風船のように = Love Like a Balloon; 長い髪のコマンドー = Long-Haired Commando; 杏仁豆腐的恋愛 = Annin Tofu Love; 夢が踊る大地 = Land Where Dreams Dance; 逢瀬ゆめみし = Dreaming of Our Tryst.
- Magazines and books on the profile pages: 高一時代 = Koichi Jidai; 少女フレンド = Shojo Friend; キネマ旬報 = Kinema Junpo; スクリーン = Screen; ティーンルック = Teen Look; 赤旗 = Akahata; 文芸春秋 = Bungei Shunju; ガロ = Garo; キンダーブック = Kinder Book; 太陽 = Taiyo; 古今和歌集 = Kokin Wakashu. Also ダッコちゃん = Dakko-chan; 百人一首 = Hyakunin Isshu; 貝合わせ = shell matching; X攻撃 = X Attack.
- Signs: 権操書店 = Gonzo Books; 佐渡酒店 = Sado Liquors; ゴンゾモーター = Gonzo Motor; スーパージェル = Super Jell; コケコーラ = Koke-Cola; スポビタンＤ = Spovitan D; さくらカラー = Sakura Color; ホワイトライアン = White Lyan; タバコはライアン = Tobacco Lyan; 多摩交通 = Tama Bus; インベーダー軍団 = Invader Army; 吹奏楽部 = Brass Band; 漫画研究部 = Manga Club. Guesses: 三河屋 = Mikawa Shop; デンソー = Denso.
- 超科学デザイン = Superscience Design; 多摩川絶対防衛線 = Hold the Tama River Line (movie title and caption).

## Decisions from earlier batches
- 新幹線 -> Shinkansen, or bullet train where the words explain it; ひかり号 -> the Hikari.
- Running phrases, always the same: 了解、イージス！ -> "Roger, A.E.G.I.S.!"; 地球防衛開始！ -> "Commence Earth defense!" (only the battle banner says "EARTH DEFENSE START!!": the game joins one 地球防衛 picture to 開始, 完了, 失敗 or 続行); 必ず、これに勝て！ -> "You must win this!"; ゲート……オープン！ -> "Gate... Open!"; Kageyama's 『X』のゲートを開く者よ -> "Farewell, you who open the Gate of X!"
- キビシー！ -> "Yeesh, harsh!"; バッハハーイ -> "Bye-byeee!"; シェー！ -> "Sheeeh!"; エッチ、スケッチ、ワンタッチ -> "Pervert! Creep! Peeping Pete!"; モーレツ -> "super-duper", "like mad".
- 本作戦の目的は「...」です。頑張ってください。 -> `Mission objective: "...!" Good luck out there.`
