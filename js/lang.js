// Fiches des langues étudiées. Les réglages de langue sont stockés séparément de la
// progression pour qu'un changement de progression ne fasse pas perdre le choix de langue.
const LANG_PACKS = {
    nl: {
        code: 'nl',
        nom: 'néerlandais',
        nomPropre: 'Nederlands',
        variante: 'néerlandais de Flandre',
        ttsLang: 'nl-NL',
        micLang: 'nl-NL',
        voixPrefixe: 'nl',
        modules: ['dehet', 'separables', 'ordre', 'nt2lex', 'cvo', 'micFrCue', 'contenusNl']
    },
    en: {
        code: 'en',
        nom: 'anglais',
        nomPropre: 'English',
        variante: 'anglais (britannique ou américain courant)',
        ttsLang: 'en-GB',
        micLang: 'en-GB',
        voixPrefixe: 'en',
        modules: ['vocabulaire', 'conjugaison', 'fondations', 'routineMots', 'cours', 'discuter', 'ecouter', 'dire']
    },
    es: {
        code: 'es',
        nom: 'espagnol',
        nomPropre: 'Español',
        variante: "espagnol d'Espagne (castillan courant, tú et vosotros)",
        ttsLang: 'es-ES',
        micLang: 'es-ES',
        voixPrefixe: 'es',
        modules: ['vocabulaire', 'conjugaison', 'fondations', 'routineMots', 'cours', 'discuter', 'ecouter', 'dire',
            'complet'] // « complet » : blocs, el / la, nombres, situations avec kit, écoutes (décembre 2026)
    },
    ru: {
        code: 'ru', nom: 'russe', nomPropre: 'Русский', variante: 'russe standard',
        ttsLang: 'ru-RU', micLang: 'ru-RU', voixPrefixe: 'ru', modules: ['atelierPhonetique']
    },
    ar: {
        code: 'ar', nom: 'arabe standard moderne', nomPropre: 'العربية الفصحى', variante: 'arabe standard moderne',
        ttsLang: 'ar-SA', micLang: 'ar-SA', voixPrefixe: 'ar', modules: ['atelierPhonetique']
    }
};

const STUDY_LANG_STORAGE_KEY = 'nl_study_lang';
let _currentStudyLang = 'nl';
try {
    const savedStudyLang = localStorage.getItem(STUDY_LANG_STORAGE_KEY);
    if (savedStudyLang && LANG_PACKS[savedStudyLang]) _currentStudyLang = savedStudyLang;
} catch (e) { /* Le stockage local peut être désactivé. */ }

function setStudyLang(code) {
    if (!LANG_PACKS[code]) return false;
    _currentStudyLang = code;
    try { localStorage.setItem(STUDY_LANG_STORAGE_KEY, code); } catch (e) { /* La valeur reste en mémoire. */ }
    return true;
}

function studyLangCode() { return _currentStudyLang; }
function studyLang() { return LANG_PACKS[studyLangCode()] || LANG_PACKS.nl; }
function langHas(moduleName) { return studyLang().modules.includes(moduleName); }
// Néerlandais, ou langue qui a le contenu complet (espagnol depuis décembre 2026).
function langFull() { return studyLangCode() === 'nl' || langHas('complet'); }

// Version des données d'une langue : À CHANGER quand ses fichiers changent avec le code, sinon le
// téléphone sert d'abord les anciens (sw.js garde les données en cache).
const LANG_DATA_V = { es: '20261219c' };
function langDataV() { return LANG_DATA_V[studyLangCode()] ? '?v=' + LANG_DATA_V[studyLangCode()] : ''; }

// Clé de stockage local propre à la langue (le néerlandais garde ses clés d'origine).
function langLS(key) { return studyLangCode() === 'nl' ? key : key + '_' + studyLangCode(); }

// ===== Articles =====
const LANG_ARTICLES = { nl: { list: ['de', 'het'], re: /^(de|het)\s+/i, any: /^(de|het|een)\s+/i, quiz: /^(de|het)\s+/i },
    // los / las : retirés comme les autres, mais jamais demandés dans « El ou la ? ».
    es: { list: ['el', 'la'], re: /^(el|la|los|las)\s+/i, any: /^(el|la|los|las|un|una|unos|unas)\s+/i, quiz: /^(el|la)\s+/i } };
function langArticles() { return LANG_ARTICLES[studyLangCode()] || LANG_ARTICLES.nl; }
// Texte selon la langue étudiée (néerlandais par défaut).
function langPick(nl, es) { return studyLangCode() === 'es' ? es : nl; }
function langStripArt(s) { return String(s || '').replace(langArticles().any, '').trim(); }

// ===== Textes de l'app et consignes Gemini dans la langue étudiée =====
// L'app a été écrite pour le néerlandais : des centaines de phrases (écrans, consignes du tuteur,
// prompts) disent « en néerlandais », « de ou het », 🇳🇱… Plutôt que de les dupliquer, elles sont
// adaptées au dernier moment quand on étudie l'espagnol : à l'affichage (MutationObserver), à la
// voix française (conjAudioSpeak) et dans les prompts (GeminiService). Rien ne change en néerlandais.
const LANG_ADAPT = {
    es: {
        test: /de espagnol|le espagnol|n[ée]erland|nederl|🇳🇱|\bNL\b|\bhet\b|perfectum|flandre|flamand|op tijd|volgende|nog eens|langzamer|weet ik niet/i,
        rules: [
            [/néerlandais (de Flandre|courant de Flandre|standard de Flandre)/g, "espagnol d'Espagne"],
            [/\b([dD])u néerlandais\b/g, (m, d) => (d === 'D' ? 'De' : 'de') + " l'espagnol"],
            [/\b([aA])u néerlandais\b/g, (m, a) => (a === 'A' ? 'À' : 'à') + " l'espagnol"],
            [/\b([lL])e néerlandais\b/g, "$1'espagnol"], [/\b([lL])a néerlandaise\b/g, "$1'espagnole"],
            [/\b([dD])e néerlandais\b/g, "$1'espagnol"],
            [/néerlandaise(s?)\b/g, 'espagnole$1'],
            [/\b(?!(?:sans|dans|plus|pas|très|toujours|mais|puis|vers|parcours|cours|discours|français)\s)([\wàâéèêëîïôûùç'-]+[sx]) néerlandais\b/g, '$1 espagnols'],
            [/\b([dDlLjJ])e espagnol/g, "$1'espagnol"],
            [/néerlandophone/g, 'hispanophone'], [/néerlandais/g, 'espagnol'], [/Néerlandais/g, 'Espagnol'], [/NÉERLANDAIS/g, 'ESPAGNOL'],
            [/\bNederlands (d'abord|seulement)/g, 'Espagnol $1'], [/\bNederlandse?\b/g, 'español'], [/🇳🇱/g, '🇪🇸'],
            [/\bNL\b(?! Mastery)/g, 'ES'],
            [/\bDe ou het\b/g, 'El ou la'], [/\bde ou het\b/g, 'el ou la'], [/\bDE ou HET\b/g, 'EL ou LA'],
            [/\bde( ?)\/( ?)het\b/g, 'el$1/$2la'], [/\bde, het\b/g, 'el, la'], [/« de tafel »/g, '« la mesa »'],
            [/(^|[^"\w#-])imperfectum(?!["\w-])/g, '$1pretérito indefinido'], [/(^|[^"\w#-])perfectum(?!["\w-])/g, '$1pretérito perfecto'],
            [/« op tijd »/g, '« a tiempo »'], [/« het hangt ervan af »/g, '« depende de »'],
            [/\bvolgende\b/g, 'siguiente'], [/\bnog eens\b/g, 'otra vez'], [/\blangzamer\b/g, 'más despacio'], [/\bweet ik niet\b/g, 'no sé']
        ],
        // En plus, dans les prompts seulement (jamais à l'écran : une phrase traduite peut parler de la Belgique).
        prompt: [
            // Exemples des consignes communes, remplacés par de vrais exemples espagnols.
            ['« ik heb naar de markt gegaan » → « Ah, je bent naar de markt gegaan? Leuk! En wat heb je gekocht? »', '« ayer he ido al mercado y compraba fruta » → « Ah, ¿fuiste al mercado y compraste fruta? ¡Qué bien! ¿Y qué más hiciste? »'],
            ['« … een huisgenoot, bedoel je? »', '« … ¿un compañero de piso, dices? »'], ['« Een huisgenoot, bedoel je? »', '« ¿Un compañero de piso, dices? »'],
            ['« Nee, ik bedoelde eigenlijk… »', '« No, me refería a… »'],
            [/« hoe zeg je… »/g, '« ¿cómo se dice…? »'], [/« ik weet niet hoe je dat zegt »/g, '« no sé cómo se dice »'],
            ['« ik wil een rendez-vous prendre met de dokter »', '« quiero prendre un rendez-vous con el médico »'],
            ['« ik moet gaan », « tot later »', '« me tengo que ir », « hasta luego »'], [/« Ja, laten we gaan »/g, '« Sí, vamos »'], [/« Oké, ik kom mee »/g, '« Vale, voy contigo »'],
            ['« Sorry, kunt u dat herhalen? »', '« Perdona, ¿puedes repetir? »'],
            ['inversion après un adverbe, de ou het, perfectum avec zijn, place du verbe dans la subordonnée', "ser ou estar, por ou para, indefinido ou imperfecto, subjonctif après « quiero que », accord de l'adjectif"],
            ['inversion après un adverbe, el ou la, pretérito perfecto avec zijn, place du verbe dans la subordonnée', "ser ou estar, por ou para, indefinido ou imperfecto, subjonctif après « quiero que », accord de l'adjectif"],
            ['vouvoiement (u)', 'vouvoiement (usted)'], [/([tT])utoiement \(jij\)/g, '$1utoiement (tú)'],
            // Cours guidés et « faire le point ».
            ['« Ah, u heet dus… »', '« Ah, así que te llamas… »'], ['« ik ben Joas »', '« soy Joas »'],
            ['le week-end dernier (passé composé)', 'le week-end dernier (pretérito indefinido)'], ['(zullen, gaan)', '(ir a, futuro)'],
            ['(omdat, want, daarom)', '(porque, por eso, aunque)'], ['(als ik … zou …)', '(si tuviera…, haría…)'],
            [/Tu es un Flamand chaleureux/g, 'Tu es un Espagnol chaleureux'],
            // Travail : entretiens, situations, réunions, mails.
            ['phrases courtes, verbe à la fin dans les subordonnées, inversion après un élément en tête', 'phrases courtes, temps du passé, ser et estar, subjonctif quand il le faut'],
            ['« Oké. » ou « Ah ja, ik zie het. »', '« Vale. » ou « Ah, ya veo. »'], ['« Ik bedoel eigenlijk… »', '« Me refería a… »'],
            ['« Ik zie dat je hier al in de productie gewerkt hebt, hoe was dat? »', '« Veo que ya has trabajado aquí en producción, ¿qué tal fue? »'],
            ['« wie is daarvoor verantwoordelijk? »', '« ¿quién se encarga de eso? »'], ['« ten vroegste = au plus tôt »', '« como muy pronto = au plus tôt »'],
            ['[plaats]', '[ciudad]'], ['(uitstel)', '(aplazamiento)'], ['(lakkerij)', '(lacado)'], ['(zagerij)', '(corte)'], [/L'apprenant \(« jij »\)/g, "L'apprenant (« tú »)"], [/à l'apprenant \(jij\)/g, "à l'apprenant (tú)"],
            [/\bBelgique\b/g, 'Espagne'], [/\bbelges?\b/g, 'espagnol'],
            [/(qui vit et travaille|qui vit|qui travaille|comme on la dit vraiment|parlé) en (Flandre|Belgique)/g, '$1 en Espagne'],
            [/\ben Flandre\b/g, 'en Espagne'], [/\bde Flandre\b/g, "d'Espagne"], [/\bla Flandre\b/g, "l'Espagne"], [/\bFlandre\b/g, 'Espagne'],
            [/\bflamand(e?)(s?)\b/g, 'espagnol$1$2'], [/pas de « ge \/ gij »/g, 'pas de tournures sud-américaines']
        ]
    }
};
// Phrase qui parle vraiment de la Belgique ou du néerlandais : un caractère invisible la protège des
// remplacements ci-dessus (retiré avant la voix par langSayText).
function langKeep(fr) { return studyLangCode() === 'nl' ? fr : String(fr || '').replace(/([nN]éer)(land)/g, '$1\u200B$2').replace(/([bB]el)(g)/g, '$1\u200B$2'); }
function langSayText(t) { return studyLangCode() === 'nl' ? t : String(langAdaptText(t)).replace(/\u200B/g, ''); }
// Dans un prompt, ce que l'apprenant a dit ou ce qu'on sait de lui n'est jamais adapté.
const LANG_PROMPT_KEEP = /^(?:APPRENANT|Apprenant|CANDIDAT|Candidat|TOI|Toi)(?: \(EN FRANÇAIS\))? : .*$|^(?:Ce que tu sais|Ce dont tu te souviens|Séance précédente|Ce qu'il a dit plus tôt)[^\n]*$/gm;
// Un fait sur lui (CV, notes, offre collée, ce qu'il a dicté) mis dans un prompt : encadré par un
// caractère invisible, jamais adapté (« master en Belgique », « néerlandais B2 » restent vrais).
function langFact(t) { return studyLangCode() === 'nl' ? t : '\u0002' + t + '\u0002'; }
function langAdaptText(text, isPrompt) {
    const A = LANG_ADAPT[studyLangCode()];
    if (!A || text == null) return text;
    let s = String(text);
    if (!A.test.test(s)) return isPrompt ? s.replace(/\u0002/g, '') : text;
    if (!isPrompt && s.trim().toLowerCase() === 'néerlandais') return text; // traduction d'un mot du vocabulaire
    const kept = [];
    if (isPrompt) s = s.replace(/\u0002([\s\S]*?)\u0002/g, (m, t) => '\u0001' + (kept.push(t) - 1) + '\u0001').replace(LANG_PROMPT_KEEP, m => '\u0001' + (kept.push(m) - 1) + '\u0001');
    A.rules.forEach(([re, to]) => { s = s.replace(re, to); });
    if (isPrompt) { A.prompt.forEach(([re, to]) => { s = s.replace(re, to); }); while (/\u0001\d+\u0001/.test(s)) s = s.replace(/\u0001(\d+)\u0001/g, (m, i) => kept[i]); }
    return s;
}
// Écran : textes, aides de saisie, infobulles. Exclusion : attribut data-noadapt (choix de la langue).
function langAdaptDom() {
    if (!LANG_ADAPT[studyLangCode()] || typeof MutationObserver === 'undefined') return;
    const ATTRS = ['placeholder', 'title', 'aria-label'];
    const skip = el => !!(el && el.closest && el.closest('[data-noadapt], script, style, textarea'));
    const textNode = n => { const v = n.nodeValue; if (!v || skip(n.parentElement)) return; const t = langAdaptText(v); if (t !== v) n.nodeValue = t; };
    const attrs = el => ATTRS.forEach(a => { const v = el.getAttribute && el.getAttribute(a); if (!v || skip(el.parentElement)) return; const t = langAdaptText(v); if (t !== v) el.setAttribute(a, t); });
    const walk = root => {
        if (root.nodeType === 3) { textNode(root); return; }
        if (root.nodeType !== 1) return;
        attrs(root);
        root.querySelectorAll('[placeholder], [title], [aria-label]').forEach(attrs);
        const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
        while (w.nextNode()) textNode(w.currentNode);
    };
    const start = () => {
        walk(document.body);
        new MutationObserver(list => list.forEach(m => {
            if (m.type === 'characterData') textNode(m.target);
            else if (m.type === 'attributes') attrs(m.target);
            else m.addedNodes.forEach(walk);
        })).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
    };
    if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
    ['confirm', 'prompt'].forEach(k => { const f = window[k].bind(window); window[k] = (m, d) => f(langAdaptText(m), d); });
}
langAdaptDom();

// ===== Nombres en espagnol =====
const ES_UNITS = ['cero', 'uno', 'dos', 'tres', 'cuatro', 'cinco', 'seis', 'siete', 'ocho', 'nueve', 'diez', 'once', 'doce', 'trece', 'catorce', 'quince',
    'dieciséis', 'diecisiete', 'dieciocho', 'diecinueve', 'veinte', 'veintiuno', 'veintidós', 'veintitrés', 'veinticuatro', 'veinticinco', 'veintiséis',
    'veintisiete', 'veintiocho', 'veintinueve'];
const ES_TENS = ['', '', '', 'treinta', 'cuarenta', 'cincuenta', 'sesenta', 'setenta', 'ochenta', 'noventa'];
const ES_HUNDREDS = ['', 'ciento', 'doscientos', 'trescientos', 'cuatrocientos', 'quinientos', 'seiscientos', 'setecientos', 'ochocientos', 'novecientos'];
// gender : 'm' / 'f' devant un nom (« veintiún euros », « doscientas personas »), absent = nombre seul.
function esNumberWords(n, gender) {
    n = Math.floor(n);
    const below1000 = (x, g) => {
        if (x === 100) return 'cien';
        const h = Math.floor(x / 100), r = x % 100;
        let hw = ES_HUNDREDS[h];
        if (g === 'f' && h >= 2) hw = hw.replace(/os$/, 'as');
        let rw = '';
        if (r || !h) rw = r < 30 ? ES_UNITS[r] : ES_TENS[Math.floor(r / 10)] + (r % 10 ? ' y ' + ES_UNITS[r % 10] : '');
        if (g && /uno$/.test(rw)) rw = g === 'f' ? rw.replace(/uno$/, 'una') : r === 21 ? 'veintiún' : rw.replace(/uno$/, 'un');
        return [hw, rw].filter(Boolean).join(' ');
    };
    if (n < 1000) return below1000(n, gender);
    const m = Math.floor(n / 1e6), th = Math.floor((n % 1e6) / 1000), rest = n % 1000;
    return [m ? (m === 1 ? 'un millón' : below1000(m, 'm') + ' millones') : '', th ? (th > 1 ? below1000(th, gender || 'm') + ' ' : '') + 'mil' : '',
        rest ? below1000(rest, gender) : ''].filter(Boolean).join(' ');
}
function esDigitGroup(g) { return g[0] === '0' ? g.split('').map(d => ES_UNITS[d]).join(' ') : esNumberWords(Number(g)); }
function esNumMakeItem(lvl) {
    const rnd = n => Math.floor(Math.random() * n), x = Math.random(), es = n => n.toLocaleString('es-ES');
    const NOUNS = [['euros', 'm'], ['personas', 'f'], ['kilómetros', 'm'], ['kilos', 'm'], ['entradas', 'f'], ['habitantes', 'm']];
    const qty = n => { const [w, g] = NOUNS[rnd(NOUNS.length)]; return { kind: 'quantite', label: 'Quantité', show: es(n) + ' ' + w, digits: String(n), readings: [esNumberWords(n, g) + (n >= 1e6 && n % 1e6 === 0 ? ' de ' : ' ') + w] }; };
    const price = (e, c) => ({ kind: 'prix', label: 'Prix', show: es(e) + (c ? ',' + String(c).padStart(2, '0') : '') + ' €', digits: e + (c ? String(c).padStart(2, '0') : ''), alts: c && c < 10 ? [e + String(c)] : [],
        readings: [esNumberWords(e, 'm') + (e === 1 ? ' euro' : ' euros') + (c ? ' con ' + esNumberWords(c) : '')] });
    const year = () => { const n = rnd(2) ? 1950 + rnd(50) : 2000 + rnd(30); return { kind: 'annee', label: 'Année', show: String(n), digits: String(n), readings: [esNumberWords(n)] }; };
    const tel = () => { let s = '6'; while (s.length < 9) s += rnd(10); const g = [s.slice(0, 3), s.slice(3, 5), s.slice(5, 7), s.slice(7)];
        return { kind: 'tel', label: 'Numéro de téléphone', show: g.join(' '), digits: s, readings: [g.map(esDigitGroup).join(', '), s.split('').map(d => ES_UNITS[d]).join(', ')] }; };
    if (lvl === 'facile') return x < 0.45 ? qty(rnd(98) + 2) : x < 0.85 ? price(rnd(58) + 2, [0, 50, 25, 75, 99, 10][rnd(6)]) : qty((rnd(9) + 1) * 100);
    if (lvl === 'difficile') return x < 0.45 ? qty([rnd(90000) + 10000, rnd(900000) + 100000, (rnd(9) + 1) * 1e6 + rnd(1000) * 1000][rnd(3)]) : x < 0.65 ? price(rnd(9900) + 100, rnd(99) + 1) : x < 0.85 ? tel() : year();
    return x < 0.4 ? qty([rnd(900) + 100, rnd(900) + 100, rnd(9000) + 1000, (rnd(98) + 2) * 1000, rnd(90) + 10][rnd(5)]) : x < 0.65 ? price(rnd(480) + 2, rnd(2) ? rnd(99) + 1 : 0) : x < 0.85 ? tel() : year();
}
// Ce qu'il a dit ou écrit → suites de chiffres possibles (« seiscientos doce, treinta y cuatro » → 61234).
function esNumCandidates(text) {
    const strip = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    const map = {};
    ES_UNITS.forEach((w, i) => { map[strip(w)] = i; });
    ES_TENS.forEach((w, i) => { if (w) map[w] = i * 10; });
    ES_HUNDREDS.forEach((w, i) => { if (w) { map[w] = i * 100; map[w.replace(/os$/, 'as')] = i * 100; } });
    Object.assign(map, { cien: 100, un: 1, una: 1, veintiun: 21, veintiuna: 21 });
    const t = strip(String(text || '').toLowerCase()).replace(/(\d)[.\s](?=\d{3}\b)/g, '$1').replace(/(\d),(?=\d)/g, '$1 con ');
    const tokens = t.split(/[^a-z0-9,;]+|(?=[,;])/).filter(Boolean);
    const parts = [];
    let cur = null, high = 0, y = false;   // cur : groupe en cours sous mille ; high : milliers et millions déjà dits
    const flush = () => { if (cur !== null || high) parts.push(String(high + (cur || 0))); cur = null; high = 0; y = false; };
    tokens.forEach(w => {
        if (/^[,;]/.test(w)) { flush(); w = w.slice(1); if (!w) return; }
        if (w === 'y') { y = true; return; }
        if (w === 'mil') { const k = (cur === null ? 1 : cur) * 1000; high = Math.floor(high / 1e6) * 1e6 + k; cur = null; y = false; return; }
        if (w === 'millon' || w === 'millones') { high = (cur === null ? 1 : cur) * 1e6; cur = null; return; }
        if (/^\d+$/.test(w)) { if (/^0/.test(w) || cur !== null || (high && w.length > 3)) { flush(); parts.push(w); } else cur = Number(w); return; }
        const v = map[w];
        if (v === undefined) { flush(); return; }
        const fits = cur !== null && v > 0 && (y ? cur % 10 === 0 && v < 10 : cur % 100 === 0 && cur > 0 && v < 100);
        if (cur === null) cur = v; else if (fits) cur += v; else { flush(); cur = v; }
        y = false;
    });
    flush();
    return [parts.join('')];
}
const ES_NUM_MEMO = [
    ['De 16 à 29, en un seul mot', 26],
    ['À partir de 31 : « y » entre la dizaine et l\'unité', 47],
    ['Cent tout rond : cien', 100],
    ['Cent et quelque : ciento, sans « y »', 187],
    ['Trois centaines irrégulières : quinientos, setecientos, novecientos', 579],
    ['Mil ne prend jamais « un » devant', 1250],
    ['Un millón, et « de » devant le nom : un millón de euros', 1000000],
    ['Un grand nombre complet', 2345678]
];
