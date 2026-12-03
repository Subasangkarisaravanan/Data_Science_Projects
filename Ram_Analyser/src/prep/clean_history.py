
"""
RAM_Analyser - Intelligent Browser History Cleaning

Classification pipeline:
1. Extract domain and search engine.
2. Extract Google, Bing and DuckDuckGo search queries.
3. Apply search-query classification rules.
4. Apply page-title classification rules.
5. Apply known-domain classification rules.
6. Apply AI zero-shot classification to unresolved activities.
7. Apply confidence thresholds.
8. Export cleaned history and manual-review records.

Designed for Python 3.10.
"""

import os
import re
import tempfile

from pathlib import Path
from urllib.parse import urlparse, parse_qs

import pandas as pd

from src.config.paths import (
    RAW_HISTORY,
    CLEAN_HISTORY,
    PROCESSED_DIR,
    CLASSIFICATION_REVIEW,
)


# =========================================================
# CONFIGURATION
# =========================================================

AI_ENABLED = True

AI_MODEL = "facebook/bart-large-mnli"

AI_BATCH_SIZE = 16

AI_MIN_CONFIDENCE = 0.25
AI_MIN_MARGIN = 0.02

# Set to True to see progress for AI classification.
SHOW_AI_PROGRESS = True

CATEGORIES = [
    "Entertainment",
    "Shopping",
    "Social Media",
    "Education",
    "Work",
    "News",
    "Technology",
    "Finance",
    "Gaming",
    "Personal",
    "Other"
]


# =========================================================
# INTENT CLASSIFICATION RULES
# =========================================================

# Classification is context-sensitive:
# explicit study/preparation intent is checked before broad recruitment-board
# terms; explicit recruitment and professional work activities remain Work.
# Remaining category priority follows the order below.

INTENT_RULES = {

    "Work": [
        r"\bjobs?\b",
        r"\bjob vacancies?\b",
        r"\bgovernment job\b",
        r"\bgovt job\b",
        r"\bprivate job\b",
        r"\bwork from home\b",
        r"\bremote job\b",
        r"\bcareer opportunities?\b",
        r"\brecruitments?\b",
        r"\bapply online\b",
        r"\bonline apply\b",
        r"\bhiring\b",
        r"\bvacancies?\b",
        r"\bjob applications?\b",
        r"\bjob search\b",
        r"\bresume\b",
        r"\bwalk in interview\b",
        r"\bplacement\b",
        r"\bfreelance jobs?\b",
        r"\bpart time jobs?\b",
        r"\bfull time jobs?\b",
        r"\btnhrce\b",
        r"\bhrce recruitment\b",
        r"\bgds online apply\b",
        r"\bgramin dak sevak\b",
        r"\bration shop job\b",
        r"\blaw firm jobs?\b",
        r"\blaw work from home jobs?\b",
        r"\becourts?\b",
        r"\be filing\b",
        r"\befiling\b",
        r"\bcourt case filing\b",
        r"\bcase filing\b",
        r"\bnew case filing\b",
        r"\bcase management\b",
        r"\bmy cases\b",
        r"\bsearch cases\b",
        r"\bvakalat\b",
        r"\bpleadings?\b",
        r"\bupload pleadings\b",
        r"\bcourt fee\b",
        r"\bcase fee\b",
        r"\bassign partners to case\b",
        r"\blegal aid application\b",
        r"\bjobs without exam\b",
        r"\bjob notification\b",
        r"\brecruitment notification\b",
        r"\bservice now\b",
        r"\bservicenow\b",
        r"\boffice 365\b",
        r"\bmicrosoft teams\b",
        r"\bsharepoint\b",
        r"\bpower automate\b",
        r"\bemployee portal\b",
        r"\bcompany portal\b",
    ],

    "Education": [
        r"\btutorials?\b",
        r"\bonline courses?\b",
        r"\bcourses\b",
        r"\blearning\b",
        r"\blearn\b",
        r"\bstudy materials?\b",
        r"\bsyllabus\b",
        r"\bquestion papers?\b",
        r"\bprevious year questions\b",
        r"\bexam preparation\b",
        r"\bpractice questions\b",
        r"\bpractice books?\b",
        r"\btext ?books?\b",
        r"\bbooks? pdf\b",
        r"\btraining\b",
        r"\bcertification\b",
        r"\bcoursera\b",
        r"\budemy\b",
        r"\bgeeksforgeeks\b",
        r"\bhackerrank\b",
        r"\bleetcode\b",
        r"\bguvi\b",
        r"\bpython tutorial\b",
        r"\bjava tutorial\b",
        r"\bprogramming tutorial\b",
        r"\bpython course\b",
        r"\bjava course\b",
        r"\bdata science course\b",
        r"\bsap training\b",
        r"\bmachine learning course\b",
        r"\bcriminal procedure code\b",
        r"\bbharatiya nagarik suraksha sanhita\b",
        r"\blaw books?\b",
        r"\blegal books?\b",
        r"\bcompetitive exams?\b",
        r"\bexam syllabus\b",
        r"\binterview questions\b",
        r"\bhow to learn\b",
        r"\bnotes pdf\b",
        r"\bcollege admission\b",
    ],

    "Personal": [
        r"\bmatrimony\b",
        r"\bmarriage profile\b",
        r"\bbride profile\b",
        r"\bgroom profile\b",
        r"\bhoroscope\b",
        r"\bastrology\b",
        r"\bbirth chart\b",
        r"\bpersonal documents\b",
        r"\bfamily details\b",
        r"\bpersonal interest\b",
        r"\blaw firms? near me\b",
        r"\blawyer near me\b",
        r"\badvocate near me\b",
        r"\bnearby lawyer\b",
        r"\bnearby advocate\b",
        r"\bpersonal services\b",
        r"\bservices near me\b",
        r"\bshops near me\b",
        r"\brestaurants near me\b",
        r"\bsalon near me\b",
        r"\bclinics near me\b",
        r"\bcurrent location\b",
    ],

    "Shopping": [
        r"\bamazon\b",
        r"\bflipkart\b",
        r"\bmeesho\b",
        r"\bshopsy\b",
        r"\bmyntra\b",
        r"\bajio\b",
        r"\bshopping\b",
        r"\bbuy online\b",
        r"\bproduct price\b",
        r"\bprice comparison\b",
        r"\bdiscounts?\b",
        r"\boffers\b",
        r"\bbest deals\b",
        r"\blaptop price\b",
        r"\bmobile price\b",
        r"\bbest phone\b",
        r"\bbest laptop\b",
        r"\bproduct review\b",
        r"\bonline shopping\b",
        r"\bshopping website\b",
        r"\bkeyboard price\b",
        r"\bheadphones price\b",
    ],

    "Finance": [
        r"\bbank accounts?\b",
        r"\bnet banking\b",
        r"\bonline banking\b",
        r"\bcredit cards?\b",
        r"\bdebit cards?\b",
        r"\bpersonal loans?\b",
        r"\bhome loans?\b",
        r"\bemi calculator\b",
        r"\bmutual funds?\b",
        r"\bstock markets?\b",
        r"\bshare markets?\b",
        r"\binvestments?\b",
        r"\binsurance\b",
        r"\bincome tax\b",
        r"\btax filing\b",
        r"\bpaytm\b",
        r"\bphonepe\b",
        r"\bgpay\b",
        r"\bgoogle pay\b",
        r"\bupi payment\b",
        r"\bfixed deposits?\b",
        r"\binterest rates?\b",
        r"\bfinancial planning\b",
    ],

    "Technology": [
        r"\bgithub\b",
        r"\bstack ?overflow\b",
        r"\bartificial intelligence\b",
        r"\bmachine learning\b",
        r"\bdeep learning\b",
        r"\bdata science\b",
        r"\bchatgpt\b",
        r"\bclaude ai\b",
        r"\bgenerative ai\b",
        r"\bcloud computing\b",
        r"\bcloud technology\b",
        r"\baws\b",
        r"\bazure\b",
        r"\bsql server\b",
        r"\bdatabase\b",
        r"\bsoftware development\b",
        r"\bsoftware engineering\b",
        r"\bprogramming language\b",
        r"\bpython programming\b",
        r"\bpower bi\b",
        r"\bcyber security\b",
        r"\bapi documentation\b",
        r"\btechnical documentation\b",
        r"\btechnology trends\b",
        r"\bsoftware tools\b",
    ],

    "Social Media": [
        r"\bfacebook\b",
        r"\binstagram\b",
        r"\btwitter\b",
        r"\bx com\b",
        r"\bwhatsapp\b",
        r"\btelegram\b",
        r"\bsnapchat\b",
        r"\binstagram reels\b",
        r"\bsocial media\b",
        r"\bfacebook profile\b",
    ],

    "Entertainment": [
        r"\bnetflix\b",
        r"\bhotstar\b",
        r"\bjiohotstar\b",
        r"\bprime video\b",
        r"\bprimevideo\b",
        r"\byoutube\b",
        r"\bmovies\b",
        r"\bmovie reviews\b",
        r"\btamil movies\b",
        r"\bweb series\b",
        r"\bott\b",
        r"\bsongs\b",
        r"\bmusic\b",
        r"\bcinema\b",
        r"\bmovie trailer\b",
        r"\bcelebrity\b",
        r"\bactors?\b",
        r"\bactresses\b",
        r"\bmovie download\b",
        r"\bmovie streaming\b",
    ],

    "News": [
        r"\blatest news\b",
        r"\bbreaking news\b",
        r"\btoday news\b",
        r"\bindia news\b",
        r"\bworld news\b",
        r"\bpolitical news\b",
        r"\bnews updates\b",
        r"\bcurrent affairs\b",
        r"\bnews headlines\b",
        r"\blive news\b",
        r"\bbbc news\b",
        r"\bcnn news\b",
        r"\bndtv news\b",
    ],

    "Gaming": [
        r"\bsteam games\b",
        r"\bepic games\b",
        r"\bonline games\b",
        r"\bvideo games\b",
        r"\bgaming\b",
        r"\bfree fire\b",
        r"\bpubg\b",
        r"\bminecraft\b",
        r"\bgame download\b",
        r"\bplaystation\b",
        r"\bxbox\b",
    ],
}


# =========================================================
# DOMAIN CLASSIFICATION RULES
# =========================================================

DOMAIN_RULES = {

    "Entertainment": [
        "netflix.com",
        "hotstar.com",
        "primevideo.com",
        "youtube.com",
        "jiohotstar.com",
        "spotify.com",
    ],

    "Shopping": [
        "amazon.in",
        "amazon.com",
        "flipkart.com",
        "meesho.com",
        "myntra.com",
        "ajio.com",
        "shopsy.in",
    ],

    "Social Media": [
        "facebook.com",
        "instagram.com",
        "twitter.com",
        "x.com",
        "whatsapp.com",
        "telegram.org",
        "snapchat.com",
    ],

    "Education": [
        "coursera.org",
        "udemy.com",
        "geeksforgeeks.org",
        "hackerrank.com",
        "leetcode.com",
        "guvi.in",
        "w3schools.com",
        "khanacademy.org",
    ],

    "Work": [
        "outlook.com",
        "office.com",
        "office365.com",
        "workday.com",
        "servicenow.com",
        "sharepoint.com",
        "teams.microsoft.com",
        "ecourts.gov.in",
        "ecourts-services.nic.in",
    ],

    "Technology": [
        "github.com",
        "stackoverflow.com",
        "chatgpt.com",
        "openai.com",
        "claude.ai",
        "developer.mozilla.org",
    ],

    "Finance": [
        "paytm.com",
        "phonepe.com",
    ],

    "Gaming": [
        "steampowered.com",
        "epicgames.com",
    ],

    "News": [
        "bbc.com",
        "bbc.co.uk",
        "cnn.com",
        "ndtv.com",
        "thehindu.com",
        "indianexpress.com",
    ],

    "Personal": [
        "mkmmatrimony.com",
    ],
}


# =========================================================
# AI CLASSIFICATION LABELS
# =========================================================

AI_LABELS = {

    "Entertainment":
        "movies, music, television shows, streaming services, celebrities and entertainment",

    "Shopping":
        "online shopping, products, product prices, product comparisons, stores and purchasing",

    "Social Media":
        "social networking, social media platforms, messaging and social profiles",

    "Education":
        "education, learning, academic studies, tutorials, books, courses, exam preparation, study materials, law studies, legal education and learning legal concepts",

    "Work":
        "employment, jobs, recruitment, job vacancies, government recruitment, career opportunities, workplace activities, professional legal practice, advocate work, court case filing, e-filing, vakalat, case management, pleadings, court fees and legal case research",

    "News":
        "current affairs, breaking news, politics, world news and news articles",

    "Technology":
        "technology, software, programming, artificial intelligence, machine learning, databases, cloud computing and IT",

    "Finance":
        "banking, financial services, loans, investments, insurance, stock markets and taxation",

    "Gaming":
        "video games, online games, gaming platforms and game-related activities",

    "Personal":
        "personal interests, matrimony, astrology, local services, lawyers, nearby businesses and personal activities",

    "Other":
        "an unrelated, unknown or unclear browsing activity that does not fit the other categories",
}

AI_LABEL_TO_CATEGORY = {
    label: category
    for category, label in AI_LABELS.items()
}


# =========================================================
# COMPILE REGULAR EXPRESSIONS ONCE
# =========================================================

COMPILED_RULES = {

    category: [
        re.compile(pattern, re.IGNORECASE)
        for pattern in patterns
    ]

    for category, patterns in INTENT_RULES.items()
}


# =========================================================
# DOMAIN EXTRACTION
# =========================================================

def extract_domain(url):

    try:

        hostname = urlparse(
            str(url)
        ).hostname or ""

        hostname = hostname.lower()

        if hostname.startswith("www."):
            hostname = hostname[4:]

        return hostname

    except (TypeError, ValueError):

        return ""


# =========================================================
# SEARCH ENGINE DETECTION
# =========================================================

def get_search_engine(url):

    try:

        host = (
            urlparse(str(url)).hostname or ""
        ).lower()

        if host.startswith("www."):
            host = host[4:]

        if host.startswith("google."):
            return "Google"

        if host == "bing.com" or host.endswith(".bing.com"):
            return "Bing"

        if (
            host == "duckduckgo.com"
            or host.endswith(".duckduckgo.com")
        ):
            return "DuckDuckGo"

        return None

    except (TypeError, ValueError):

        return None


# =========================================================
# SEARCH QUERY EXTRACTION
# =========================================================

def extract_search_query(url):

    try:

        parsed = urlparse(str(url))

        engine = get_search_engine(url)

        if not engine:
            return None

        if engine in ("Google", "Bing"):

            if "/search" not in parsed.path:
                return None

        if engine == "DuckDuckGo":

            if parsed.path not in ("", "/"):
                return None

        params = parse_qs(parsed.query)

        query = (
            params.get("q", [None])[0]
            or params.get("query", [None])[0]
        )

        return query.strip() if query else None

    except (TypeError, ValueError):

        return None


# =========================================================
# TEXT NORMALIZATION
# =========================================================

def normalize_text(value):

    if value is None:
        return ""

    value = str(value).lower()

    # Retain letters, numbers and spaces.
    value = re.sub(
        r"[^\w\s]",
        " ",
        value,
        flags=re.UNICODE
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.strip()


# =========================================================
# RULE-BASED CLASSIFICATION
# =========================================================

def rule_based_category(text):

    text = normalize_text(text)

    if not text:
        return None

    # Explicit learning/preparation intent should win over a broad exam-board
    # or recruitment-site name (for example, "TNPSC syllabus" is Education,
    # while "TNPSC recruitment apply" is Work).
    education_match = any(
        pattern.search(text)
        for pattern in COMPILED_RULES.get("Education", [])
    )
    recruitment_match = any(
        pattern.search(text)
        for pattern in COMPILED_RULES.get("Work", [])
    )

    explicit_recruitment_terms = (
        "recruitment", "vacancy", "vacancies", "job", "jobs",
        "hiring", "apply online", "online apply", "job notification",
        "recruitment notification", "career opportunity", "career opportunities",
        "job application", "job applications", "gds online apply",
        "gramin dak sevak", "walk in interview", "work from home"
    )
    has_explicit_recruitment_intent = any(
        term in text for term in explicit_recruitment_terms
    )

    if education_match and not has_explicit_recruitment_intent:
        return "Education"

    # Keep the configured category priority for all other matches.
    for category, patterns in COMPILED_RULES.items():

        if any(pattern.search(text) for pattern in patterns):
            return category

    return None


# =========================================================
# DOMAIN-BASED CLASSIFICATION
# =========================================================

def domain_based_category(domain):

    domain = str(domain).lower().strip()

    if not domain:
        return None

    for category, domains in DOMAIN_RULES.items():

        for known_domain in domains:

            if (
                domain == known_domain
                or domain.endswith("." + known_domain)
            ):

                return category

    return None


# =========================================================
# LOAD AI CLASSIFIER
# =========================================================

def load_classifier():

    if not AI_ENABLED:
        print("AI classification disabled.")
        return None

    try:

        import torch

        from transformers import pipeline

        device = (
            0 if torch.cuda.is_available() else -1
        )

        print(
            "\nLoading AI classification model...",
            flush=True
        )

        classifier = pipeline(
            "zero-shot-classification",
            model=AI_MODEL,
            device=device
        )

        print(
            "AI model loaded:",
            "GPU" if device == 0 else "CPU",
            flush=True
        )

        return classifier

    except Exception as exc:

        print(
            "AI model unavailable. "
            "Using rule and domain classification only.",
            flush=True
        )

        print(
            "Reason:",
            exc,
            flush=True
        )

        return None


# =========================================================
# AI CLASSIFICATION
# =========================================================

def classify_ai_batch(
    classifier,
    texts,
    batch_size=AI_BATCH_SIZE
):

    if classifier is None or not texts:
        return {}

    # Remove duplicates while preserving order.
    unique_texts = list(
        dict.fromkeys(
            text
            for text in texts
            if isinstance(text, str) and text.strip()
        )
    )

    results = {}

    labels = list(
        AI_LABELS.values()
    )

    total = len(unique_texts)

    if total == 0:
        return results

    print(
        f"\nUnique activities requiring AI: {total:,}",
        flush=True
    )

    try:

        for start in range(
            0,
            total,
            batch_size
        ):

            batch = unique_texts[
                start:start + batch_size
            ]

            outputs = classifier(
                batch,
                candidate_labels=labels,
                hypothesis_template=(
                    "This browser activity is about {}."
                ),
                multi_label=False,
                truncation=True,
                batch_size=batch_size
            )

            if isinstance(outputs, dict):
                outputs = [outputs]

            for text, output in zip(batch, outputs):

                scores = output["scores"]

                best_score = float(scores[0])

                second_score = (
                    float(scores[1])
                    if len(scores) > 1
                    else 0.0
                )

                category = AI_LABEL_TO_CATEGORY.get(
                    output["labels"][0],
                    "Other"
                )

                margin = (
                    best_score - second_score
                )

                results[text] = (
                    category,
                    best_score,
                    margin
                )

            if SHOW_AI_PROGRESS:

                completed = min(
                    start + len(batch),
                    total
                )

                print(
                    f"AI classification: "
                    f"{completed:,}/{total:,}",
                    flush=True
                )

    except Exception as exc:

        print(
            "\nAI batch classification failed:",
            exc,
            flush=True
        )

        print(
            "Unclassified AI records will be marked Other.",
            flush=True
        )

    return results


# =========================================================
# PREPARE AI INPUT
# =========================================================

def make_ai_text(row):

    query = row["search_query"]

    title = row["_page_title"]

    domain = row["domain"]

    query = (
        str(query).strip()
        if pd.notna(query)
        else ""
    )

    title = (
        str(title).strip()
        if pd.notna(title)
        else ""
    )

    domain = (
        str(domain).strip()
        if pd.notna(domain)
        else ""
    )

    if query:

        text = (
            f"Search query: {query}. "
            f"Page title: {title}"
        )

    else:

        text = (
            f"Website: {domain}. "
            f"Page title: {title}"
        )

    return normalize_text(text)


# =========================================================
# FINAL CLASSIFICATION
# =========================================================

def resolve_final_category(row, ai_results):

    rule_category = row["_rule_cat"]

    # Rule-based result has highest priority.
    if pd.notna(rule_category) and rule_category:

        return (
            rule_category,
            1.0,
            "Rule"
        )

    ai_text = row["_ai_text"]

    category, score, margin = ai_results.get(
        ai_text,
        ("Other", 0.0, 0.0)
    )

    if category == "Other":

        return (
            "Other",
            score,
            "AI_Other"
        )

    if (
        score < AI_MIN_CONFIDENCE
        or margin < AI_MIN_MARGIN
    ):

        return (
            "Other",
            score,
            "LowConfidence"
        )

    return (
        category,
        score,
        "AI"
    )


# =========================================================
# SAFE CSV EXPORT
# =========================================================

def save_csv_safely(dataframe, destination):

    destination = Path(destination)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fd, temporary_path = tempfile.mkstemp(
        prefix="clean_history_",
        suffix=".csv",
        dir=str(destination.parent)
    )

    os.close(fd)

    try:

        dataframe.to_csv(
            temporary_path,
            index=False
        )

        os.replace(
            temporary_path,
            destination
        )

    except Exception:

        if os.path.exists(temporary_path):
            os.remove(temporary_path)

        raise


# =========================================================
# MAIN PIPELINE
# =========================================================

def main():

    print(
        "\n========== INTELLIGENT BROWSER HISTORY CLASSIFICATION ==========",
        flush=True
    )

    print(
        "Loading:",
        RAW_HISTORY,
        flush=True
    )

    if not os.path.isfile(RAW_HISTORY):

        raise FileNotFoundError(
            RAW_HISTORY
        )

    # ---------------------------------------------
    # LOAD RAW HISTORY
    # ---------------------------------------------

    df = pd.read_csv(
        RAW_HISTORY,
        low_memory=False
    )

    required_columns = {
        "timestamp",
        "url"
    }

    missing_columns = (
        required_columns - set(df.columns)
    )

    if missing_columns:

        raise ValueError(
            f"Raw history missing columns: "
            f"{sorted(missing_columns)}"
        )

    original_count = len(df)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "timestamp",
            "url"
        ]
    ).copy()

    df["url"] = df["url"].astype(str)

    if df.empty:

        raise ValueError(
            "No valid browser history records found."
        )

    # ---------------------------------------------
    # PREPARE TITLES
    # ---------------------------------------------

    title_col = next(
        (
            column
            for column in (
                "title",
                "page_title",
                "page title"
            )
            if column in df.columns
        ),
        None
    )

    if title_col:

        df["_page_title"] = (
            df[title_col]
            .fillna("")
            .astype(str)
        )

    else:

        df["_page_title"] = ""

    # ---------------------------------------------
    # PREPARE BROWSER AND PROFILE
    # ---------------------------------------------

    for column in (
        "browser",
        "profile"
    ):

        if column not in df.columns:
            df[column] = "unknown"

        df[column] = (
            df[column]
            .fillna("unknown")
            .astype(str)
        )

    # ---------------------------------------------
    # DOMAIN AND SEARCH EXTRACTION
    # ---------------------------------------------

    print(
        "\nExtracting domains and search queries...",
        flush=True
    )

    df["domain"] = df["url"].map(
        extract_domain
    )

    df["search_engine"] = df["url"].map(
        get_search_engine
    )

    df["search_query"] = df["url"].map(
        extract_search_query
    )

    print(
        "Total records:",
        len(df),
        flush=True
    )

    print(
        "Invalid records removed:",
        original_count - len(df),
        flush=True
    )

    print(
        "Records with page titles:",
        int(df["_page_title"].ne("").sum()),
        flush=True
    )

    print(
        "Search engine visits:",
        int(df["search_engine"].notna().sum()),
        flush=True
    )

    print(
        "Search queries extracted:",
        int(df["search_query"].notna().sum()),
        flush=True
    )

    # ---------------------------------------------
    # RULE-BASED CLASSIFICATION
    # ---------------------------------------------

    print(
        "\nApplying search-query classification...",
        flush=True
    )

    df["_query_rule"] = df[
        "search_query"
    ].apply(
        lambda value: (
            rule_based_category(value)
            if pd.notna(value)
            else None
        )
    )

    print(
        "Applying page-title classification...",
        flush=True
    )

    df["_title_rule"] = df[
        "_page_title"
    ].apply(
        rule_based_category
    )

    print(
        "Applying domain classification...",
        flush=True
    )

    df["_domain_rule"] = df[
        "domain"
    ].apply(
        domain_based_category
    )

    # ---------------------------------------------
    # RESOLVE RULE PRIORITY
    # ---------------------------------------------

    def resolve_rules(row):

        for column in (
            "_query_rule",
            "_title_rule",
            "_domain_rule"
        ):

            value = row[column]

            if pd.notna(value) and value:

                return value

        return None

    df["_rule_cat"] = df.apply(
        resolve_rules,
        axis=1
    )

    rule_count = int(
        df["_rule_cat"].notna().sum()
    )

    print(
        f"Rule-classified records: {rule_count:,}",
        flush=True
    )

    # ---------------------------------------------
    # PREPARE AI INPUT ONLY FOR UNRESOLVED ROWS
    # ---------------------------------------------

    print(
        "\nPreparing unresolved activities for AI...",
        flush=True
    )

    df["_ai_text"] = df.apply(
        make_ai_text,
        axis=1
    )

    needs_ai = df["_rule_cat"].isna()

    unique_texts = (
        df.loc[
            needs_ai,
            "_ai_text"
        ]
        .dropna()
        .drop_duplicates()
        .tolist()
    )

    print(
        f"Records requiring AI: {int(needs_ai.sum()):,}",
        flush=True
    )

    print(
        f"Unique AI activities: {len(unique_texts):,}",
        flush=True
    )

    # ---------------------------------------------
    # LOAD AND RUN AI
    # ---------------------------------------------

    ai_results = {}

    if unique_texts and AI_ENABLED:

        classifier = load_classifier()

        if classifier is not None:

            ai_results = classify_ai_batch(
                classifier,
                unique_texts
            )

    # ---------------------------------------------
    # FINAL CLASSIFICATION
    # ---------------------------------------------

    print(
        "\nGenerating final categories...",
        flush=True
    )

    final_results = [
        resolve_final_category(row, ai_results)
        for row in df.to_dict("records")
    ]

    df["category"] = [
        result[0]
        for result in final_results
    ]

    df["confidence"] = [
        result[1]
        for result in final_results
    ]

    df["method"] = [
        result[2]
        for result in final_results
    ]

    # ---------------------------------------------
    # CLEAN INTERNAL COLUMNS
    # ---------------------------------------------

    df.drop(
        columns=[
            "_page_title",
            "_query_rule",
            "_title_rule",
            "_domain_rule",
            "_rule_cat",
            "_ai_text"
        ],
        inplace=True,
        errors="ignore"
    )

    # ---------------------------------------------
    # CATEGORY VALIDATION
    # ---------------------------------------------

    invalid_categories = (
        set(df["category"].dropna().unique())
        - set(CATEGORIES)
    )

    if invalid_categories:

        raise ValueError(
            f"Unexpected categories: {invalid_categories}"
        )

    # ---------------------------------------------
    # MANUAL REVIEW DATA
    # ---------------------------------------------

    review = df[
        df["method"].isin(
            [
                "LowConfidence",
                "AI_Other"
            ]
        )
    ].copy()

    # ---------------------------------------------
    # SAVE OUTPUTS
    # ---------------------------------------------

    os.makedirs(
        PROCESSED_DIR,
        exist_ok=True
    )

    print(
        "\nSaving classification results...",
        flush=True
    )

    save_csv_safely(
        df,
        CLEAN_HISTORY
    )

    save_csv_safely(
        review,
        CLASSIFICATION_REVIEW
    )

    # ---------------------------------------------
    # SUMMARY
    # ---------------------------------------------

    print(
        "\n========== CLASSIFICATION COMPLETED ==========",
        flush=True
    )

    print(
        f"Original records: {original_count:,}",
        flush=True
    )

    print(
        f"Valid records: {len(df):,}",
        flush=True
    )

    print(
        f"Rule-classified records: {rule_count:,}",
        flush=True
    )

    print(
        f"AI-classified records: "
        f"{int(df['method'].eq('AI').sum()):,}",
        flush=True
    )

    print(
        f"Other/low-confidence records: "
        f"{int(df['category'].eq('Other').sum()):,}",
        flush=True
    )

    print(
        f"Manual-review records: {len(review):,}",
        flush=True
    )

    print(
        "\nCategory distribution:",
        flush=True
    )

    print(
        df["category"]
        .value_counts()
        .to_string(),
        flush=True
    )

    print(
        "\nClassification methods:",
        flush=True
    )

    print(
        df["method"]
        .value_counts()
        .to_string(),
        flush=True
    )

    print(
        "\nCleaned history saved:",
        CLEAN_HISTORY,
        flush=True
    )

    print(
        "Classification review saved:",
        CLASSIFICATION_REVIEW,
        flush=True
    )


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()
