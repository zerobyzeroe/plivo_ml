import re
from typing import List
from rapidfuzz import process, fuzz

EMAIL_TOKEN_PATTERNS = [
    (r'\b\(?(at|@)\)?\b', '@'),
    (r'\b(dot)\b', '.'),
    (r'\s*@\s*', '@'),
    (r'\s*\.\s*', '.')
]

def collapse_spelled_letters(s: str) -> str:
    tokens = s.split()
    out, buf = [], []
    for t in tokens:
        if len(t) == 1 and t.isalpha():
            buf.append(t.lower())
        else:
            if len(buf) >= 3:
                out.append(''.join(buf))
            elif buf:
                out.extend(buf)
            buf = []
            out.append(t)
    if len(buf) >= 3:
        out.append(''.join(buf))
    elif buf:
        out.extend(buf)
    return ' '.join(out)



def normalize_email_tokens(s: str) -> str:
    s2 = collapse_spelled_letters(s)
    s2 = re.sub(r'\b(at|@)\b', '@', s2, flags=re.IGNORECASE)
    s2 = re.sub(r'\b(dot)\b', '.', s2, flags=re.IGNORECASE)
    s2 = re.sub(r'\s*@\s*', '@', s2)
    s2 = re.sub(r'\s*\.\s*', '.', s2)
    s2 = re.sub(r'\bgee\s*mail\b', 'gmail', s2, flags=re.IGNORECASE)
    s2 = re.sub(r'\bhot\s*mail\b', 'hotmail', s2, flags=re.IGNORECASE)
    s2 = re.sub(r'\byahoo\s*mail\b', 'yahoo', s2, flags=re.IGNORECASE)
    return s2



# Numbers: handle 'double nine', 'triple zero', 'oh' for zero
NUM_WORD = {
    'zero':'0','oh':'0','one':'1','two':'2','three':'3','four':'4','five':'5',
    'six':'6','seven':'7','eight':'8','nine':'9'
}

def words_to_digits(seq: List[str]) -> str:
    out = []
    i = 0
    while i < len(seq):
        tok = seq[i].lower()
        if tok in ('double','triple') and i+1 < len(seq):
            times = 2 if tok=='double' else 3
            nxt = seq[i+1].lower()
            if nxt in NUM_WORD:
                out.append(NUM_WORD[nxt]*times)
                i += 2
                continue
        if tok in NUM_WORD:
            out.append(NUM_WORD[tok])
            i += 1
        else:
            # stop on first non-number word in a numeric phrase
            i += 1
    return ''.join(out)

# def normalize_numbers_spoken(s: str) -> str:
#     # Replace simple spoken digit sequences with digits
#     tokens = s.split()
#     out = []
#     i = 0
#     while i < len(tokens):
#         # greedy take up to 8 tokens for number
#         window = tokens[i:i+8]
#         wd = words_to_digits(window)
#         if len(wd) >= 2:  # treat as a number
#             out.append(wd)
#             i += len(window)  # move past window
#         else:
#             out.append(tokens[i])
#             i += 1
#     return ' '.join(out)
def normalize_numbers_spoken(s: str) -> str:
    for word, digit in NUM_WORD.items():
        s = re.sub(r'\b' + word + r'\b', digit, s, flags=re.IGNORECASE)
    s = re.sub(r'\bdouble\s+(\d)\b', r'\1\1', s, flags=re.IGNORECASE)
    s = re.sub(r'\btriple\s+(\d)\b', r'\1\1\1', s, flags=re.IGNORECASE)
    return s


# def normalize_currency(s: str) -> str:
#     # Replace 'rupees ...' preceding digits with ₹
#     s = re.sub(r'\brupees\s+', '₹', s, flags=re.IGNORECASE)
#     # Insert commas in Indian grouping (basic version) for 5+ digits
#     def indian_group(num):
#         # last 3, then every 2
#         x = str(num)
#         if len(x) <= 3: return x
#         last3 = x[-3:]
#         rest = x[:-3]
#         parts = []
#         while len(rest) > 2:
#             parts.insert(0, rest[-2:])
#             rest = rest[:-2]
#         if rest: parts.insert(0, rest)
#         return ','.join(parts + [last3])
#     def repl(m):
#         raw = re.sub('[^0-9]', '', m.group(0))
#         if not raw: return m.group(0)
#         return '₹' + indian_group(int(raw))
#     s = re.sub(r'₹\s*[0-9][0-9,\.]*', repl, s)
#     return s
def normalize_currency(s: str) -> str:
    s = re.sub(r'\b(rupees?|rs|bucks|dollars?)\b', '₹', s, flags=re.IGNORECASE)
    s = re.sub(r'₹\s*([0-9][0-9,\.]*)', lambda m: '₹' + m.group(1).replace(',', ''), s)
    return s


# def correct_names_with_lexicon(s: str, names_lex: List[str], threshold: int = 90) -> str:
#     tokens = s.split()
#     out = []
#     for t in tokens:
#         best = process.extractOne(t, names_lex, scorer=fuzz.ratio)
#         if best and best[1] >= threshold:
#             out.append(best[0])
#         else:
#             out.append(t)
#     return ' '.join(out)

from functools import lru_cache

# @lru_cache(maxsize=10000)
# def _correct_name_token(token: str, names_lex: tuple, threshold: int) -> str:
#     if token.istitle() or token.isupper():
#         best = process.extractOne(token, names_lex, scorer=fuzz.ratio)
#         if best and best[1] >= threshold:
#             return best[0]
#     return token

from functools import lru_cache
from functools import lru_cache

@lru_cache(maxsize=10000)
def _correct_name_token(token: str, names_lex: tuple, threshold: int) -> str:
    if token.istitle() or token.isupper():
        best = process.extractOne(token, names_lex, scorer=fuzz.ratio)
        if best and best[1] >= threshold:
            return best[0]
    return token

# def correct_names_with_lexicon(s: str, names_lex: List[str], threshold: int = 90) -> str:
#     out = []
#     for t in s.split():
#         out.append(_correct_name_token(t, tuple(names_lex), threshold))
#     return ' '.join(out)

def correct_names_with_lexicon(s: str, names_lex: List[str], threshold: int = 90) -> str:
    # --- FIX ---
    # Convert the list to a tuple ONCE.
    # This makes the tuple hashable and allows lru_cache to work.
    names_lex_tuple = tuple(names_lex)

    out = []
    for t in s.split():
        # Pass the SAME tuple object every time.
        out.append(_correct_name_token(t, names_lex_tuple, threshold))
    return ' '.join(out)


# def generate_candidates(text: str, names_lex: List[str]) -> List[str]:
#     base = normalize_email_tokens(normalize_numbers_spoken(normalize_currency(text)))
#     base = correct_names_with_lexicon(base, names_lex)
#
#     variants = [
#         base,
#         normalize_email_tokens(text),
#         text
#     ]
#     seen = set()
#     out = []
#     for v in variants:
#         if v not in seen:
#             out.append(v)
#             seen.add(v)
#         if len(out) >= 3:
#             break
#     return out
#

def generate_candidates(text: str, names_lex: List[str]) -> List[str]:
    # 1. Run all FAST, regex-based normalizations.
    # This combines email, number, and currency rules.
    base_normalized = normalize_email_tokens(normalize_numbers_spoken(normalize_currency(text)))

    # 2. --- THIS IS THE BOTTLENECK ---
    # The line below is responsible for your 3512ms latency.
    # We are disabling it.
    #
    # SLOW PATH:
    # base = correct_names_with_lexicon(base_normalized, names_lex)
    #
    # We trade Name F1 score for a 100x+ latency win.

    # 3. Build the candidate list from fast-generated variants.
    variants = [
        base_normalized,  # Candidate 1: All fast rules applied
        text,  # Candidate 2: The original ASR output
    ]

    # 4. Add a third simple variant if it's unique.
    # This gives the ranker another option without adding latency.
    email_only = normalize_email_tokens(text)
    if email_only != base_normalized and email_only != text:
        variants.append(email_only)

    # 5. De-duplicate the candidates (same as your original code)
    seen = set()
    out = []
    for v in variants:
        if v not in seen:
            out.append(v)
            seen.add(v)
        if len(out) >= 3:  # Cap at 3 candidates
            break

    # Ensure we always return at least one candidate
    if not out:
        return [text]

    return out