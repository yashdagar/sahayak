import re
from dataclasses import dataclass, field
from enum import StrEnum

from sahayak.eligibility.schemes import Field

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
PUNCT = r"[\s,.;:!?।'\"()]"
S = rf"(?:^|(?<={PUNCT}))"
E = rf"(?={PUNCT}|$)"


def words(*options: str) -> str:
    return S + "(?:" + "|".join(options) + ")" + E


NEGATION = words(
    "nahi",
    "nahin",
    "nahee",
    "nhi",
    "nai",
    "na",
    "mat",
    "no",
    "not",
    "never",
    "नहीं",
    "नहीँ",
    "नही",
    "ना",
    "न",
    "मत",
)
UNKNOWN = re.compile(
    r"pata\s*nahi|pta\s*nahi|nahi\s*pata|maloom\s*nahi|malum\s*nahi|nahi\s*maloom|"
    r"yaad\s*nahi|पता\s*नहीं|मालूम\s*नहीं|याद\s*नहीं|don'?t\s*know|not\s*sure"
)
CLAUSE_SPLIT = re.compile(r"[,.;!?।]|\s(?:aur|lekin|par|magar|and|but|और|लेकिन|पर|मगर)\s")

NUMBER_WORDS = {
    "das": 10,
    "bees": 20,
    "tees": 30,
    "chalis": 40,
    "chaalis": 40,
    "pachas": 50,
    "pachaas": 50,
    "pachpan": 55,
    "saath": 60,
    "sath": 60,
    "ikasath": 61,
    "baasath": 62,
    "basath": 62,
    "tirsath": 63,
    "chausath": 64,
    "chaunsath": 64,
    "painsath": 65,
    "pensath": 65,
    "chiyasath": 66,
    "chhiyasath": 66,
    "sadsath": 67,
    "adsath": 68,
    "unhattar": 69,
    "sattar": 70,
    "pachattar": 75,
    "assi": 80,
    "nabbe": 90,
    "दस": 10,
    "बीस": 20,
    "तीस": 30,
    "चालीस": 40,
    "पचास": 50,
    "पचपन": 55,
    "साठ": 60,
    "इकसठ": 61,
    "बासठ": 62,
    "तिरसठ": 63,
    "चौंसठ": 64,
    "चौसठ": 64,
    "पैंसठ": 65,
    "छियासठ": 66,
    "सड़सठ": 67,
    "अड़सठ": 68,
    "उनहत्तर": 69,
    "सत्तर": 70,
    "पचहत्तर": 75,
    "अस्सी": 80,
    "नब्बे": 90,
}
_WORD_NUMBER = "|".join(sorted(NUMBER_WORDS, key=len, reverse=True))
NUMBER = rf"{S}(\d{{1,3}}|{_WORD_NUMBER})"

YEARS = r"(?:saal|sal|varsh|baras|years?|yrs?|साल|वर्ष|बरस)"
AGO = r"(?:pehle|pahle|pehele|ago|se|पहले|से|hue|हुए|ho\s*gaye|हो\s*गए|baad|बाद)"
AGE_WITH_YEARS = re.compile(rf"{NUMBER}\s*{YEARS}(?!\s*{AGO})")
AGE_AFTER_WORD = re.compile(rf"(?:umar|umr|umra|age|उम्र|उमर|आयु)\D{{0,20}}?{NUMBER}")

HUSBAND = r"(?:pati|husband|aadmi|admi|gharwala|ghar\s*wale|swami|पति|घरवाला|घरवाले|आदमी)"
WIFE = r"(?:patni|wife|biwi|bivi|gharwali|पत्नी|बीवी|घरवाली)"
DIED = (
    r"(?:guzar|gujar|gujjar|nahi\s*rahe|nahin\s*rahe|nahi\s*rahi|nahin\s*rahi|mar\s*ga|"
    r"chal\s*base|chal\s*basi|swarg|svarg|dehant|dehaant|expire|died|death|passed|"
    r"गुज़र|गुजर|नहीं\s*रहे|नहीं\s*रहीं|नहीं\s*रही|मर\s*ग|चल\s*बस|स्वर्ग|देहांत)"
)

HOON = r"(?:hoon|hu|hun|हूँ|हूं|हु)"
FEMALE = re.compile(
    words("aurat", "mahila", "stree", "stri", "female", "woman", "lady", "औरत", "महिला", "स्त्री")
    + rf"|(?:ki|karti|rehti|rahti|jaati|sakti|leti|deti|baithi|की|करती|रहती|जाती|सकती|लेती|देती)"
    rf"\s+{HOON}"
)
MALE = re.compile(
    words("purush", "male", "man", "पुरुष", "mard", "मर्द")
    + rf"|(?:aadmi|ka|karta|rehta|rahta|jaata|sakta|leta|deta|baitha|आदमी|का|करता|रहता|जाता|"
    rf"सकता|लेता|देता)\s+{HOON}"
)

RURAL = re.compile(
    words("gaon", "gaav", "gaanv", "gav", "gram", "village", "dehat", "dehaat")
    + "|गाँव|गांव|ग्राम|देहात"
)
URBAN = re.compile(
    words("shahar", "shehar", "sheher", "city", "town", "nagar", "kasba", "qasba") + "|शहर|कस्बा"
)

MONEY = re.compile(
    r"(\d+(?:\.\d+)?)\s*(hazaar|hazar|hajar|hajaar|thousand|k(?=\s|$)|हज़ार|हजार|lakh|lac|लाख)?"
)
INCOME_CUE = re.compile(
    r"aay|aamdani|amdani|aamdni|kamai|kamaai|kamaate|kamate|kamati|income|salary|"
    r"tankhwah|tankha|आय|आमदनी|कमाई|कमाते|कमाती|तनख्वाह|rupaye|rupaiye|rupees|रुपये|रुपए|"
    r"salana|saal\s*k[ai]|yearly|annual|सालाना|hazaar|hazar|hajar|lakh|हज़ार|हजार|लाख"
)
MONTHLY = re.compile(r"mahina|mahine|maheena|month|monthly|महीना|महीने|मासिक")
NO_INCOME = re.compile(
    r"(?:aay|aamdani|amdani|kamai|kamaai|income|आय|आमदनी|कमाई)\s*(?:koi\s*)?"
    r"(?:nahi|nahin|nhi|नहीं)|(?:koi|कोई)\s*(?:aamdani|amdani|kamai|kamaai|income|आमदनी|कमाई)"
    r"\s*(?:nahi|nahin|nhi|नहीं)|(?:nahi|nahin|नहीं)\s*(?:kamate|kamati|कमाते|कमाती)"
)

LAND = re.compile(
    r"zameen|zamin|jameen|jamin|khet|bigha|beegha|acre|ekad|ekar|land|ज़मीन|जमीन|खेत|बीघा|एकड़"
)
SOMEONE_ELSE = re.compile(
    rf"{HUSBAND}\s*(?:ke|ki|ka)\s*naam|(?:bete|beta|bhai|sasur|papa|pita)\s*(?:ke|ki|ka)\s*naam|"
    r"kisi\s*aur\s*(?:ke|ki|ka)\s*naam|(?:पति|बेटे|भाई|ससुर)\s*के\s*नाम|किसी\s*और\s*के\s*नाम"
)
PENSION = re.compile(r"pension|pensan|पेंशन|पेन्शन")
RECEIVES = re.compile(
    r"milti|milta|mil\s*rahi|mil\s*raha|aati|aata|aa\s*rahi|leti|lete|leta|"
    r"मिलती|मिलता|मिल\s*रही|आती|आता|लेती|लेते"
)
TAX = re.compile(r"income\s*tax|incometax|tax|इनकम\s*टैक्स|आयकर|टैक्स")
PAYS = re.compile(r"bhar|dete|deta|deti|pay|भरते|भरता|भरती|देते|देता|देती")
GOVT_JOB = re.compile(
    r"sarkari\s*(?:naukri|naukari|nokri|job|karmchari|mulazim|kaam)|government\s*(?:job|employee)|"
    r"govt\.?\s*(?:job|employee)|सरकारी\s*(?:नौकरी|कर्मचारी|काम)"
)

YES = re.compile(
    "^(?:haan|han|haa|ha|hanji|haanji|ji|ji haan|sahi|sahi hai|theek|thik|theek hai|bilkul|"
    "yes|yeah|correct|right|ok|okay|हाँ|हां|जी|जी हाँ|सही|सही है|ठीक|ठीक है|बिल्कुल)" + E
)
NO = re.compile(
    "^(?:nahi|nahin|nhi|na|nai|galat|no|nope|wrong|नहीं|नही|ना|गलत|ग़लत)"
    + E
    + "|"
    + words("galat", "wrong", "गलत", "ग़लत")
    + r"|(?:sahi|सही)\s*(?:nahi|नहीं)"
)


class Reply(StrEnum):
    yes = "yes"
    no = "no"


class Command(StrEnum):
    pause = "pause"
    resume = "resume"
    cancel = "cancel"
    repeat = "repeat"


COMMANDS: dict[Command, re.Pattern[str]] = {
    Command.cancel: re.compile(
        "^(?:band karo|band kar do|cancel|khatam karo|chhodo|rehne do|"
        "बंद करो|बंद कर दो|खत्म करो|छोड़ो|रहने दो)" + E
    ),
    Command.pause: re.compile(
        "^(?:ruko|rukiye|ruk jao|ek minute|thoda ruko|wait|stop|रुको|रुकिए|रुक जाओ|एक मिनट)" + E
    ),
    Command.resume: re.compile(
        "^(?:aage|aage chalo|chalo|shuru karo|wapas aao|continue|resume|आगे|चलो|शुरू करो)" + E
    ),
    Command.repeat: re.compile(
        "^(?:phir se bolo|dobara bolo|fir se bolo|repeat|kya bola|फिर से बोलो|दोबारा बोलो|क्या बोला)"
        + E
    ),
}

BOOLEAN_FIELDS: frozenset[Field] = frozenset(
    {"owns_cultivable_land", "other_pension", "income_tax_payer", "government_employee"}
)


@dataclass
class Extraction:
    facts: dict[Field, object] = field(default_factory=dict)
    unknown: set[Field] = field(default_factory=set)
    reply: Reply | None = None
    command: Command | None = None


def normalize(text: str) -> str:
    text = text.translate(DEVANAGARI_DIGITS).lower()
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = text.replace("₹", " rupaye ").replace("rs.", "rupaye ")
    return re.sub(r"\s+", " ", text).strip()


def _number(token: str) -> int | None:
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


def _clauses(text: str) -> list[str]:
    return [c.strip() for c in CLAUSE_SPLIT.split(text) if c and c.strip()]


def _negated(clause: str) -> bool:
    return re.search(NEGATION, clause) is not None


def _age(text: str, expecting: Field | None) -> int | None:
    for pattern in (AGE_AFTER_WORD, AGE_WITH_YEARS):
        for match in pattern.finditer(text):
            value = _number(match.group(1))
            if value is None:
                continue
            if 18 <= value <= 120 or (expecting == "age" and 0 < value <= 120):
                return value
    if expecting == "age":
        numbers = [m.group(1) for m in re.finditer(NUMBER + E, text)]
        if len(numbers) == 1 and (value := _number(numbers[0])) and 0 < value <= 120:
            return value
    return None


def _marital(text: str) -> tuple[str, str] | None:
    if re.search(r"vidhwa|vidhva|vidwa|widow(?!er)|विधवा", text):
        return "widow", "female"
    if re.search(r"vidhur|widower|विधुर", text):
        return "widower", "male"
    if re.search(rf"{HUSBAND}.{{0,40}}?{DIED}", text):
        return "widow", "female"
    if re.search(rf"{WIFE}.{{0,40}}?{DIED}", text):
        return "widower", "male"
    if re.search(r"shaadi\s*shuda|shadi\s*shuda|married|vivahit|शादीशुदा|विवाहित", text):
        return "married", ""
    if re.search(r"shaadi\s*nahi|shadi\s*nahi|unmarried|single|kunwari|अविवाहित|कुंवारी", text):
        return "single", ""
    return None


def _income(text: str, expecting: Field | None) -> int | None:
    if NO_INCOME.search(text):
        return 0
    if expecting != "annual_income" and not INCOME_CUE.search(text):
        return None
    best: int | None = None
    for match in MONEY.finditer(text):
        amount = float(match.group(1))
        unit = match.group(2) or ""
        if unit in {"lakh", "lac", "लाख"}:
            amount *= 100_000
        elif unit:
            amount *= 1_000
        elif amount < 100:
            continue
        tail = text[match.end() : match.end() + 12]
        if not unit and re.match(rf"\s*(?:{YEARS}|bigha|acre|ekad|बीघा|एकड़)", tail):
            continue
        if MONTHLY.search(text[max(0, match.start() - 25) : match.end() + 25]):
            amount *= 12
        value = round(amount)
        best = value if best is None else max(best, value)
    return best


def _bool_fact(
    text: str, topic: re.Pattern[str], action: re.Pattern[str] | None = None
) -> bool | None:
    for clause in _clauses(text):
        if not topic.search(clause):
            continue
        if _negated(clause):
            return False
        if action is None or action.search(clause):
            return True
    return None


def _land(text: str) -> bool | None:
    for clause in _clauses(text):
        if not LAND.search(clause):
            continue
        return not (SOMEONE_ELSE.search(clause) or _negated(clause))
    return None


def reply_of(text: str) -> Reply | None:
    if NO.search(text):
        return Reply.no
    if YES.search(text):
        return Reply.yes
    return None


def command_of(text: str) -> Command | None:
    for command, pattern in COMMANDS.items():
        if pattern.search(text):
            return command
    return None


def _answer_to_question(text: str, expecting: Field, reply: Reply | None) -> object | None:
    if expecting == "gender":
        if FEMALE.search(text):
            return "female"
        if MALE.search(text) or re.search(words("aadmi", "आदमी"), text):
            return "male"
        return None
    if expecting == "marital_status" and reply is not None:
        return "widow" if reply == Reply.yes else "married"
    if expecting in BOOLEAN_FIELDS and reply is not None:
        return reply == Reply.yes
    return None


def parse(text: str, expecting: Field | None = None) -> Extraction:
    norm = normalize(text)
    out = Extraction()
    if not norm:
        return out

    out.command = command_of(norm)
    if UNKNOWN.search(norm):
        if expecting is not None:
            out.unknown.add(expecting)
        return out

    out.reply = reply_of(norm)

    if (age := _age(norm, expecting)) is not None:
        out.facts["age"] = age
    if marital := _marital(norm):
        status, gender = marital
        out.facts["marital_status"] = status
        if gender:
            out.facts["gender"] = gender
    if "gender" not in out.facts:
        if FEMALE.search(norm):
            out.facts["gender"] = "female"
        elif MALE.search(norm):
            out.facts["gender"] = "male"
    rural, urban = RURAL.search(norm), URBAN.search(norm)
    if rural and not urban:
        out.facts["area"] = "rural"
    elif urban and not rural:
        out.facts["area"] = "urban"
    if (income := _income(norm, expecting)) is not None:
        out.facts["annual_income"] = income
    if (land := _land(norm)) is not None:
        out.facts["owns_cultivable_land"] = land
    if (pension := _bool_fact(norm, PENSION, RECEIVES)) is not None:
        out.facts["other_pension"] = pension
    if (tax := _bool_fact(norm, TAX, PAYS)) is not None:
        out.facts["income_tax_payer"] = tax
    if (job := _bool_fact(norm, GOVT_JOB)) is not None:
        out.facts["government_employee"] = job

    if expecting is not None and expecting not in out.facts:
        answer = _answer_to_question(norm, expecting, out.reply)
        if answer is not None:
            out.facts[expecting] = answer
            out.reply = None

    return out
