// Makes the pages for search engines and for people who want to read first: the guide in four languages, the list of
// pages, and the picture that shows up when somebody shares a link. Called by build.mjs.
//
// What the game itself says comes from src/table.ts and people.toml, numbers from config.toml. Only what is new is here.
// It says that there are secrets, and never which.
import { cp, mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

export const LANGS = { en: ["English", "en_US"], es: ["Español", "es_ES"], zh: ["中文", "zh_CN"], ja: ["日本語", "ja_JP"] };
const ORDER = Object.keys(LANGS), DONATE = "https://whydonate.com/fundraising/support-100-free-open-source-github-repositories";
const where = (l) => (l === "en" ? "guide/" : `guide/${l}/`);

// Each text in the order of LANGS
const N = {
  title: ["Wait Hard guide: how to play the free 1v1 horror game", "Guía de Wait Hard: cómo jugar al juego de terror 1 contra 1 gratis", "Wait Hard 攻略：免费双人对战恐怖游戏玩法", "Wait Hard ガイド：無料の1対1ホラーゲームの遊び方"],
  about: ["Two people, one shack, one hatch in the floor. How to play Wait Hard with a friend in the browser: free, with private voice, video and text chat.", "Dos personas, una cabaña y una trampilla. Cómo jugar a Wait Hard con un amigo en el navegador: gratis, con voz, vídeo y chat privados.", "两个人，一间小屋，地上一扇暗门。在浏览器里和朋友玩 Wait Hard：免费，自带私密语音、视频和文字聊天。", "二人、小屋ひとつ、床のハッチひとつ。ブラウザで友達と遊ぶWait Hard。無料、プライベートなボイス・ビデオ・チャットつき。"],
  h1: ["Two people. One shack. One hatch in the floor.", "Dos personas. Una cabaña. Una trampilla en el suelo.", "两个人。一间小屋。地上一扇暗门。", "二人。小屋ひとつ。床のハッチひとつ。"],
  lead: ["Wait Hard is a free 1v1 horror game of patience. You both want out, and only one fits. Open the hatch and jump, or grab whoever tries. Whoever gets impatient usually loses.", "Wait Hard es un juego de terror 1 contra 1, gratuito, en el que gana la paciencia. Los dos queréis salir y solo cabe uno. Abre la trampilla y salta, o agarra a quien lo intente. Quien se impacienta suele perder.", "Wait Hard 是一款比拼耐心的免费 1 对 1 恐怖游戏。你们都想出去，却只容得下一个人。打开暗门跳下去，或者抓住想跳的人。沉不住气的人往往会输。", "Wait Hardは、忍耐力で競う無料の1対1ホラーゲームです。二人とも外に出たいのに、出られるのは一人だけ。ハッチを開けて飛び込むか、逃げようとする相手をつかむか。焦ったほうがたいてい負けます。"],
  play: ["Play now", "Jugar ahora", "立即开始", "今すぐ遊ぶ"],
  free: ["Free, in the browser, on computer and phone. No account, no ads.", "Gratis, en el navegador, en ordenador y móvil. Sin cuenta y sin anuncios.", "免费，电脑和手机的浏览器都能玩。无需账号，没有广告。", "無料。パソコンでもスマホでもブラウザで遊べます。アカウントも広告もなし。"],
  talk: ["Private voice, video and text chat", "Voz, vídeo y chat de texto, en privado", "私密的语音、视频和文字聊天", "プライベートなボイス・ビデオ・文字チャット"],
  safe: ["Talk, see each other or write while you play. Voice, video and text go straight from one device to the other, encrypted from end to end. A second lock with ML-KEM-1024, made to withstand quantum computers too, gets new keys every two minutes. Nobody else can listen in, and neither can we. Everything is off until you switch it on.", "Hablad, veos o escribid mientras jugáis. La voz, el vídeo y el texto van directamente de un dispositivo al otro, cifrados de extremo a extremo. Un segundo candado con ML-KEM-1024, pensado para resistir también a los ordenadores cuánticos, estrena claves cada dos minutos. Nadie más puede escuchar, nosotros tampoco. Todo está apagado hasta que lo enciendas.", "边玩边说话、看到对方或打字。语音、视频和文字直接在两台设备之间传输，端到端加密。另有一道基于 ML-KEM-1024 的锁，连量子计算机也考虑在内，每两分钟更换密钥。别人听不到，我们也听不到。一切默认关闭，由你开启。", "遊びながら話したり、顔を見たり、文字を送ったりできます。音声、映像、文字は端末から端末へ直接、エンドツーエンドで暗号化されて届きます。さらに、量子コンピューターにも耐えるよう設計されたML-KEM-1024の鍵を2分ごとに更新。ほかの誰にも、私たちにも聞こえません。自分でオンにするまで、すべてオフです。"],
  friend: ["Play with a friend", "Jugar con un amigo", "和朋友一起玩", "友達と遊ぶ"],
  round: ["How a round goes", "Cómo es una ronda", "一局怎么玩", "ラウンドの流れ"],
  modes: ["Three ways to play", "Tres formas de jugar", "三种玩法", "3つの遊び方"],
  practice: ["Against the computer, level 1 to 10. Start here.", "Contra el ordenador, del nivel 1 al 10. Empieza por aquí.", "与电脑对战，难度 1 到 10。从这里开始。", "コンピューターと対戦。レベルは1から10。まずはここから。"],
  quick: ["With a friend, about 10 minutes. Two rounds win, and a round lasts {0} minutes at most.", "Con un amigo, unos 10 minutos. Se gana con dos rondas, y cada una dura {0} minutos como mucho.", "和朋友玩，大约 10 分钟。先赢两局者胜，每局最多 {0} 分钟。", "友達と約10分。先に2ラウンド取れば勝ちで、1ラウンドは最長{0}分。"],
  competition: ["With a friend, best of three, without a time limit. It can take hours. Bring snacks.", "Con un amigo, al mejor de tres y sin límite de tiempo. Puede durar horas. Trae algo de picar.", "和朋友玩，三局两胜，没有时间限制。可能要打好几个小时，备好零食吧。", "友達と3本勝負、時間無制限。何時間もかかることも。おやつを用意しましょう。"],
  people: ["Who is in the shack", "Quién está en la cabaña", "小屋里有谁", "小屋にいる人たち"],
  eight: ["Choose one of eight people. Each has a small talent, and everybody can win.", "Elige a una de ocho personas. Cada una tiene un pequeño talento, y con todas se puede ganar.", "从八个人里选一个。每人都有一点小本事，用谁都能赢。", "8人から1人を選びます。それぞれに小さな特技があり、誰を選んでも勝てます。"],
  asked: ["Questions", "Preguntas", "常见问题", "よくある質問"],
  secrets: ["There are secrets in the shack. We won't say more.", "Hay secretos en la cabaña. No diremos más.", "小屋里有秘密。我们就说到这儿。", "小屋には秘密があります。これ以上は言えません。"],
  source: ["Source code", "Código fuente", "源代码", "ソースコード"],
  privacy: ["Privacy", "Privacidad", "隐私", "プライバシー"],
  donate: ["Donate", "Donar", "捐助", "寄付する"],
  made: ["Made with ❤️ by PacifAIst", "Hecho con ❤️ por PacifAIst", "PacifAIst 用 ❤️ 制作", "PacifAIstが❤️を込めて制作"],
};
const ASKED = [
  [["Is it free?", "¿Es gratis?", "免费吗？", "無料ですか？"], ["Yes, all of it. There is nothing to buy and there are no ads. The whole game is open source, and you can donate if you like it.", "Sí, entero. No hay nada que comprar ni anuncios. Todo el juego es de código abierto, y si te gusta puedes donar.", "是的，全部免费。没有内购，也没有广告。整个游戏都是开源的，喜欢的话可以捐助。", "はい、すべて無料です。課金も広告もありません。ゲーム全体がオープンソースで、気に入ったら寄付もできます。"]],
  [["Do I need an account or a download?", "¿Necesito una cuenta o descargar algo?", "需要账号或下载吗？", "アカウントやダウンロードは必要ですか？"], ["No. It runs in the browser. You open a room, and your friend comes in with its code.", "No. Funciona en el navegador. Abres una sala y tu amigo entra con el código.", "不需要。直接在浏览器里运行。你开一个房间，朋友输入房间码就能进来。", "いいえ。ブラウザで動きます。部屋を開いて、友達がコードを入力すれば入れます。"]],
  [["Can I play alone?", "¿Puedo jugar solo?", "可以一个人玩吗？", "一人でも遊べますか？"], ["Yes. Practice is a match against the computer, with ten levels.", "Sí. Práctica es una partida contra el ordenador, con diez niveles.", "可以。“练习”就是与电脑对战，共有十个难度。", "はい。「練習」ではコンピューターと対戦できます。レベルは10段階です。"]],
  [["Does it work on a phone?", "¿Funciona en el móvil?", "手机上能玩吗？", "スマホでも遊べますか？"], ["Yes, held sideways, with buttons on the screen. A phone can play against a computer.", "Sí, en horizontal y con botones en la pantalla. Un móvil puede jugar contra un ordenador.", "可以，横屏并使用屏幕按钮。手机和电脑之间也能对战。", "はい。横向きに持ち、画面のボタンで操作します。スマホとパソコンの対戦もできます。"]],
  [["Can we talk while we play?", "¿Podemos hablar mientras jugamos?", "玩的时候能聊天吗？", "遊びながら話せますか？"], ["Yes. Voice, camera and chat are in the game, off until you switch them on. They go directly between the two of you, with end-to-end, post-quantum encryption.", "Sí. El juego tiene voz, cámara y chat, apagados hasta que los enciendas. Van directamente entre vosotros dos, con cifrado poscuántico de extremo a extremo.", "可以。游戏自带语音、摄像头和文字聊天，默认关闭，由你开启。采用端到端抗量子加密，直接在你们两人之间传输。", "はい。ボイス、カメラ、チャットがあり、自分でオンにするまでオフです。耐量子のエンドツーエンド暗号化で、二人の間だけで直接やり取りされます。"]],
  [["How scary is it?", "¿Da mucho miedo?", "有多恐怖？", "どのくらい怖いですか？"], ["A little. It is dark, it creaks, and somebody may stand right behind you. It isn't made for children under 13.", "Un poco. Está oscuro, cruje, y puede que haya alguien justo detrás de ti. No está hecho para menores de 13 años.", "有一点。光线昏暗，地板吱嘎作响，也许有人就站在你身后。不适合 13 岁以下儿童。", "少しだけ。暗くて、床がきしみ、すぐ後ろに誰かが立っているかもしれません。13歳未満のお子さま向けではありません。"]],
];

const STYLE = `*{box-sizing:border-box}body{margin:0;background:#14100d;color:#eadfce;font:1.06rem/1.65 system-ui,sans-serif}main,header,footer{max-width:58rem;margin:auto;padding:0 1.2rem}a{color:#ffc24d}nav{display:flex;flex-wrap:wrap;gap:.4rem 1.1rem;align-items:center;padding:1rem 0}nav img{height:3rem;width:auto;margin-right:auto;display:block}h1,h2,h3{color:#fff3df;line-height:1.2;text-wrap:balance}h1{font-size:clamp(1.8rem,5vw,2.9rem);margin:1.6rem 0 .8rem}h2{font-size:1.6rem;margin:3rem 0 .8rem}h3{margin:0 0 .2rem;font-size:1.12rem}img{max-width:100%;height:auto;border-radius:.6rem;display:block}.go,.give{display:inline-block;background:#ffb52e;color:#241504;font-weight:700;padding:.75rem 1.6rem;border-radius:.6rem;text-decoration:none;font-size:1.15rem}.soft{color:#bcae9a}.three{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:1.2rem}figure{margin:0 0 1.8rem}figcaption{margin-top:.6rem}b{color:#fff3df}.who{display:grid;grid-template-columns:5.5rem 1fr;gap:1.1rem;margin:0 0 1.8rem}.who img{width:5.5rem}.who p{margin:.3rem 0 0}footer{text-align:center;padding:3rem 1.2rem 4rem}`;
const esc = (s) => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;");
const fill = (s, ...n) => s.replace(/\{(\d)\}/g, (_, i) => n[i]);

/** The English texts are the keys, as in words.ts. A missing one stops the build. */
async function table(here) {
  const rows = {};
  for (const line of (await readFile(join(here, "src/table.ts"), "utf8")).split("\n")) { const m = line.match(/^ {2}("(?:[^"\\]|\\.)*"): (\[.*\]),?$/); if (m) rows[JSON.parse(m[1])] = JSON.parse(m[2]); }
  return (text, l) => { if (l === "en") return text; const row = rows[text]; if (!row) throw new Error(`guide.mjs: no translation of “${text.slice(0, 60)}”`); return row[ORDER.indexOf(l) - 1]; };
}

export async function guides({ here, root, dist, config, people }) {
  const t = await table(here), site = `https://${config.game.address}/`, h = config.hatch, today = new Date().toISOString().slice(0, 10);
  const links = ORDER.map((l) => `<link rel="alternate" hreflang="${l}" href="${site}${where(l)}">`).join("") + `<link rel="alternate" hreflang="x-default" href="${site}guide/">`;
  const steps = [
    ["open", "<b>Get out through the hatch.</b> Opening it takes {0} seconds. Then click again to jump in, which takes {1} more. An escape is worth 1.00, and 1.00 wins the round.", [h.opening, h.jump]],
    ["grab", "<b>Grab whoever tries.</b> That gives you 0.50 and shuts the hatch. You can only grab while they open or jump, and a grab at air leaves you with empty hands for a moment.", []],
    ["fake", "<b>Pretend.</b> While you open the hatch, the right button lets go of the lid, as often as you like. If your rival then grabs at air, you get {0}.", [(config.points.fake / 100).toFixed(2)]],
    ["itself", "<b>Now and then the hatch opens by itself.</b> Then you only have to jump. Or you stomp it shut, and nobody goes. Can you trust each other?", []],
    ["ball", "<b>Items are rare.</b> Snowballs blind, basketballs slow down, and a sweep stuns whoever steps on it, even you. A basketball that misses stays there for anybody.", []],
    ["locker", "<b>When a locker shines, it can be opened.</b> Often it is empty, and meanwhile nobody watches the hatch.", []],
  ];
  const found = ["<b>Open a room.</b> Press Quick match or Competition, and your code is there.", "<b>Send the code</b> to your friend, or the link, or let them scan the picture.", "<b>They type it in</b> under “Have a code?”, and you are in the same shack."];
  await mkdir(join(dist, "guide"), { recursive: true });
  for (const [f] of steps) await cp(join(root, "assets/guide", `${f}.webp`), join(dist, "guide", `${f}.webp`));
  await cp(join(root, "brand/share.jpg"), join(dist, "share.jpg"));
  await cp(join(root, "brand/icon.png"), join(dist, "icon.png"));

  for (const l of ORDER) {
    const n = Object.fromEntries(Object.entries(N).map(([k, v]) => [k, v[ORDER.indexOf(l)]])), i = ORDER.indexOf(l), url = site + where(l);
    // "{sooner}" of people.toml is "{0}" in the table
    const does = (p) => { let k = 0; const used = []; const key = p.does.replace(/\d+(?:\.\d+)?/g, (x) => { used.push(x); return `{${k++}}`; }); return fill(t(key, l), ...used); };
    const facts = { "@context": "https://schema.org", "@graph": [
      { "@type": "FAQPage", inLanguage: l, mainEntity: ASKED.map(([q, a]) => ({ "@type": "Question", name: q[i], acceptedAnswer: { "@type": "Answer", text: a[i] } })) },
      { "@type": "BreadcrumbList", itemListElement: [{ "@type": "ListItem", position: 1, name: config.game.name, item: site }, { "@type": "ListItem", position: 2, name: n.title, item: url }] }] };
    const page = `<!doctype html>
<html lang="${l}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${n.title}</title>
<meta name="description" content="${esc(n.about)}">
<link rel="canonical" href="${url}">${links}
<link rel="icon" href="/icon.svg"><link rel="apple-touch-icon" href="/icon.png">
<meta property="og:type" content="article"><meta property="og:site_name" content="${config.game.name}"><meta property="og:locale" content="${LANGS[l][1]}">
<meta property="og:title" content="${esc(n.title)}"><meta property="og:description" content="${esc(n.about)}"><meta property="og:url" content="${url}">
<meta property="og:image" content="${site}share.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">${JSON.stringify(facts).replace(/</g, "\\u003c")}</script>
<style>${STYLE}</style>
</head>
<body>
<header><nav><a href="/"><img src="/logo.webp" alt="${config.game.name}" width="1200" height="516"></a>${ORDER.map((o) => (o === l ? `<span class="soft">${LANGS[o][0]}</span>` : `<a href="/${where(o)}" hreflang="${o}" lang="${o}">${LANGS[o][0]}</a>`)).join("")}</nav></header>
<main>
<h1>${n.h1}</h1>
<p>${n.lead}</p>
<p><a class="go" href="/">${n.play}</a></p>
<p class="soft">${n.free}</p>
<h2>${n.friend}</h2>
<p>${t("One code is all you need to play with a friend. No email, no password, no account.", l)}</p>
<div class="three">${found.map((f, k) => `<figure><img src="/how/${l}-${k + 1}.webp" alt="" loading="lazy"><figcaption>${t(f, l)}</figcaption></figure>`).join("")}</div>
<h2>${n.talk}</h2>
<p>${n.safe}</p>
<h2>${n.round}</h2>
${steps.map(([f, text, nums]) => { const said = fill(t(text, l), ...nums); return `<figure><img src="/guide/${f}.webp" width="1280" height="720" alt="${esc(said.match(/<b>(.*?)<\/b>/)[1])}" loading="lazy"><figcaption>${said}</figcaption></figure>`; }).join("\n")}
<p>${n.secrets}</p>
<h2>${n.modes}</h2>
<div class="three"><div><h3>${t("Practice", l)}</h3>${n.practice}</div><div><h3>${t("Quick match", l)}</h3>${fill(n.quick, config.quick.round_minutes)}</div><div><h3>${t("Competition", l)}</h3>${n.competition}</div></div>
<h2>${n.people}</h2>
<p>${n.eight}</p>
${people.map((p) => `<div class="who"><img src="/models/faces/${p.id}.webp" alt="${esc(p.name)}" loading="lazy"><div><h3>${p.name}, ${p.age}</h3><b>${t(p.skill, l)}.</b> ${does(p)}<p class="soft">${t(p.bio, l)}</p></div></div>`).join("\n")}
<h2>${n.asked}</h2>
${ASKED.map(([q, a]) => `<h3>${q[i]}</h3><p>${a[i]}</p>`).join("\n")}
<p><a class="go" href="/">${n.play}</a></p>
</main>
<footer>
<p><a href="https://discord.gg/7qjAz9CzY">Discord</a> · <a href="https://github.com/PacifAIst/waithard">${n.source}</a> · <a href="/privacy">${n.privacy}</a> · <a href="mailto:hello@pacifaist.com">hello@pacifaist.com</a></p>
<p>${n.made}</p>
<p><a class="give" href="${DONATE}">${n.donate}</a></p>
</footer>
</body>
</html>
`;
    await mkdir(join(dist, where(l)), { recursive: true });
    await writeFile(join(dist, where(l), "index.html"), page);
  }
  const also = ORDER.map((l) => `<xhtml:link rel="alternate" hreflang="${l}" href="${site}${where(l)}"/>`).join("");
  await writeFile(join(dist, "sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
<url><loc>${site}</loc><lastmod>${today}</lastmod></url>
${ORDER.map((l) => `<url><loc>${site}${where(l)}</loc><lastmod>${today}</lastmod>${also}</url>`).join("\n")}
<url><loc>${site}privacy</loc></url>
</urlset>
`);
  // Rooms are for two, not for a search engine
  await writeFile(join(dist, "robots.txt"), `User-agent: *\nDisallow: /r/\n\nSitemap: ${site}sitemap.xml\n`);
}
