import re
from zoneinfo import ZoneInfo
import pandas as pd

# قاموس العملات للدول العربية والعالمية
CURR_MAP = {
    "اليمن": "YER", "يمني": "YER", "yemen": "YER", "yer": "YER",
    "السعودية": "SAR", "سعودي": "SAR", "saudi": "SAR", "ksa": "SAR", "sar": "SAR",
    "الإمارات": "AED", "الامارات": "AED", "uae": "AED", "aed": "AED",
    "مصر": "EGP", "مصري": "EGP", "egypt": "EGP", "egp": "EGP",
    "الكويت": "KWD", "كويتي": "KWD", "kuwait": "KWD", "kwd": "KWD",
    "قطر": "QAR", "قطري": "QAR", "qatar": "QAR", "qar": "QAR",
    "عمان": "OMR", "عماني": "OMR", "oman": "OMR", "omr": "OMR",
    "البحرين": "BHD", "بحريني": "BHD", "bahrain": "BHD", "bhd": "BHD",
    "الأردن": "JOD", "الاردن": "JOD", "jordan": "JOD", "jod": "JOD",
    "العراق": "IQD", "عراقي": "IQD", "iraq": "IQD", "iqd": "IQD",
    "أمريكا": "USD", "امريكا": "USD", "دولار": "USD", "usa": "USD", "usd": "USD", "$": "USD",
    "أوروبا": "EUR", "اوروبا": "EUR", "يورو": "EUR", "eur": "EUR", "€": "EUR",
    "بريطانيا": "GBP", "uk": "GBP", "gbp": "GBP", "£": "GBP",
}

# أسعار الصرف التقريبية مقابل الدولار الأمريكي
RATES = {
    "USD": 1.0,
    "YER": 530.0,
    "SAR": 3.75,
    "AED": 3.67,
    "EGP": 50.0,
    "KWD": 0.31,
    "QAR": 3.64,
    "OMR": 0.385,
    "BHD": 0.376,
    "JOD": 0.71,
    "IQD": 1310.0,
    "EUR": 0.92,
    "GBP": 0.79,
}

# قاموس التوقيت للدول العربية والمصادر العالمية
TZ_MAP = {
    "اليمن": "Asia/Aden", "yemen": "Asia/Aden",
    "السعودية": "Asia/Riyadh", "saudi": "Asia/Riyadh", "ksa": "Asia/Riyadh",
    "الإمارات": "Asia/Dubai", "الامارات": "Asia/Dubai", "uae": "Asia/Dubai",
    "مصر": "Africa/Cairo", "egypt": "Africa/Cairo",
    "الكويت": "Asia/Kuwait", "kuwait": "Asia/Kuwait",
    "قطر": "Asia/Qatar", "qatar": "Asia/Qatar",
    "عمان": "Asia/Muscat", "oman": "Asia/Muscat",
    "البحرين": "Asia/Bahrain", "bahrain": "Asia/Bahrain",
    "الأردن": "Asia/Amman", "الاردن": "Asia/Amman", "jordan": "Asia/Amman",
    "العراق": "Asia/Baghdad", "iraq": "Asia/Baghdad",
    "المغرب": "Africa/Casablanca", "morocco": "Africa/Casablanca",
    "الجزائر": "Africa/Algiers", "algeria": "Africa/Algiers",
    "تونس": "Africa/Tunis", "tunisia": "Africa/Tunis",
    "أمريكا": "America/New_York", "امريكا": "America/New_York", "usa": "America/New_York",
    "بريطانيا": "Europe/London", "uk": "Europe/London",
    "جرينتش": "UTC", "utc": "UTC", "gmt": "UTC",
}


# دالة إزالة زوائد الكلمات الإنجليزية مثل ing, ed, s
def remove_affixes(txt):
    words = txt.split()
    res = []
    for w in words:
        if len(w) > 4 and w.lower().endswith("ing"):
            w = w[:-3]
        elif len(w) > 4 and w.lower().endswith("ed"):
            w = w[:-2]
        elif len(w) > 3 and w.lower().endswith("s") and not w.lower().endswith("ss"):
            w = w[:-1]
        res.append(w)
    return " ".join(res)


# دالة تنظيف النصوص العربية والإنجليزية
def clean_text(txt, case="lower", strip_affix=True):
    """
    تنظيف النصوص من الرموز والتشكيل، وتوحيد الحروف العربية، وتوحيد حالة الحروف الإنجليزية (كابيتال أو سمول)، وحذف الزوائد.
    """
    if not isinstance(txt, str):
        return ""

    s = txt.strip()
    if s.lower() in ["", "nan", "none", "null", "n/a", "na", "undefined", "-", "0000"]:
        return ""

    # إزالة التشكيل وتوحيد الحروف العربية المتشابهة
    s = re.sub(r"[\u064B-\u065F\u0670]", "", s)
    s = re.sub(r"[إأآا]", "ا", s)
    s = re.sub(r"ى", "ي", s)
    s = re.sub(r"ة", "ه", s)

    # إزالة الرموز غير المرغوبة وتوحيد المسافات
    s = re.sub(r"[^\w\s\u0600-\u06FF]", "", s)
    s = re.sub(r"_+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()

    # حذف الزوائد الإنجليزية مثل ing و ed
    if strip_affix:
        s = remove_affixes(s)

    # توحيد حالة الحروف (سمول أو كابيتال)
    if case == "upper":
        s = s.upper()
    elif case == "lower":
        s = s.lower()

    return s


# دالة معالجة القيم الشاذة بمقياس IQR
def handle_outliers(df, method="clip"):
    """
    اكتشاف ومعالجة القيم الشاذة في جميع الأعمدة الرقمية باستخدام مقياس المدى الربيعي (IQR).
    """
    df = df.copy()

    nums = df.select_dtypes(include=["number"]).columns
    for c in nums:

        if df[c].dropna().empty:
            continue
        q1 = df[c].quantile(0.25)
        q3 = df[c].quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue

        low = q1 - 1.5 * iqr
        high = q3 + 1.5 * iqr

        if method == "remove":
            df = df[(df[c] >= low) & (df[c] <= high)]
        else:
            df[c] = df[c].clip(lower=low, upper=high)

    return df


# دالة مستقلة للقيم الشاذة (maryam_clean.outliers)
def outliers(df, method="clip"):
    """
    معالجة القيم الشاذة في الداتا سيت بمقياس IQR لحماية دقة نماذج الذكاء الاصطناعي.
    """
    return handle_outliers(df, method=method)


# 1. الدالة الأساسية: تنظيف الداتا سيت من وإلى (maryam_clean.clean)
def clean(data, case="lower", strip_affix=True, outlier_method="clip"):
    """
    الدالة الشاملة لتنظيف الداتا سيت بالكامل:
    حذف الصفوف والأعمدة الفارغة والمكررة، إزالة الرموز، توحيد حالة الحروف (كابيتال أو سمول)،
    حذف الزوائد مثل ing، ومعالجة القيم الشاذة بمقياس IQR.
    """
    if isinstance(data, str):
        return clean_text(data, case=case, strip_affix=strip_affix)

    if isinstance(data, list):
        out = []
        for x in data:
            if isinstance(x, str):
                v = clean_text(x, case=case, strip_affix=strip_affix)
                if v != "" and v not in out:
                    out.append(v)
            elif pd.notnull(x) and x not in out:
                out.append(x)
        return out

    if isinstance(data, pd.DataFrame):
        df = data.copy()
        df = df.dropna(how="all")
        df = df.dropna(axis=1, how="all")

        t_cols = df.select_dtypes(include=["object", "string"]).columns
        for c in t_cols:
            df[c] = df[c].apply(
                lambda x: clean_text(x, case=case, strip_affix=strip_affix) if isinstance(x, str) else x
            )
            df[c] = df[c].replace("", pd.NA)

        df = df.dropna(how="all")
        df = df.drop_duplicates()
        df = handle_outliers(df, method=outlier_method)
        return df.reset_index(drop=True)

    return data


# 2. دالة الأسعار والعملات (maryam_clean.price)
def price(df, col=None, country="اليمن", from_curr="auto", rates=None, fix_outliers=True, outlier_method="clip"):
    """
    تحويل عمود الأسعار من أي عملة عالمية إلى الريال اليمني (افتراضياً) أو عملة أي دولة عربية،
    مع تنظيف الأسعار الشاذة تلقائياً بمقياس IQR حتى لا تضعف دقة الذكاء الاصطناعي.
    """
    df = df.copy()
    r_map = RATES.copy()
    if rates:
        r_map.update({k.upper(): v for k, v in rates.items()})

    dst = CURR_MAP.get(str(country).strip().lower(), str(country).upper())
    if dst not in r_map:
        dst = "YER"

    # اكتشاف عمود السعر تلقائياً إذا لم يحدده المبرمج
    if col is None:
        for c in df.columns:
            if any(k in str(c).lower() for k in ["price", "cost", "amount", "سعر", "السعر", "مبلغ"]):
                col = c
                break
        if col is None:
            raise ValueError("حددي اسم عمود السعر في معامل col")

    src_base = CURR_MAP.get(str(from_curr).strip().lower(), str(from_curr).upper())

    def conv(val):
        if pd.isna(val):
            return pd.NA
        s = str(val).strip().lower()
        src = "USD"
        if str(from_curr).lower() == "auto":
            for k, code in CURR_MAP.items():
                if k in s:
                    src = code
                    break
        else:
            src = src_base

        num_s = re.sub(r"[^\d.]", "", s)
        if not num_s:
            return pd.NA

        usd = float(num_s) / r_map[src]
        return round(usd * r_map[dst], 2)

    df[col] = pd.to_numeric(df[col].apply(conv), errors="coerce")

    # معالجة الأسعار الشاذة تلقائياً بمقياس IQR بعد التحويل
    if fix_outliers and not df[col].dropna().empty:

     q1 = df[col].quantile(0.25)
     q3 = df[col].quantile(0.75)

    iqr = q3 - q1

    if iqr > 0:
            low = q1 - 1.5 * iqr
            high = q3 + 1.5 * iqr
            if outlier_method == "remove":
                df = df[(df[col] >= low) & (df[col] <= high)]
            else:
                df[col] = df[col].clip(lower=low, upper=high).round(2)

    return df.reset_index(drop=True)


# 3. دالة الوقت والتاريخ (maryam_clean.time)
def time(df, col=None, country="اليمن", from_country="UTC", fix_outliers=True, outlier_method="clip"):
    """
    ضبط عمود الوقت والتاريخ على توقيت اليمن أو السعودية والمناطق العربية،
    مع تنظيف التواريخ الشاذة تلقائياً بمقياس IQR.
    """
    df = df.copy()

    # اكتشاف عمود الوقت تلقائياً إذا لم يحدده المبرمج
    if col is None:
        for c in df.columns:
            if any(k in str(c).lower() for k in ["time", "date", "created", "وقت", "تاريخ"]):
                col = c
                break
        if col is None:
            raise ValueError("حددي اسم عمود الوقت في معامل col")

    src_name = TZ_MAP.get(str(from_country).strip().lower(), from_country)
    dst_name = TZ_MAP.get(str(country).strip().lower(), country)

    dt = pd.to_datetime(df[col], errors="coerce")
    if dt.dt.tz is None:
        dt = dt.dt.tz_localize(ZoneInfo(src_name))
    else:
        dt = dt.dt.tz_convert(ZoneInfo(src_name))

    df[col] = dt.dt.tz_convert(ZoneInfo(dst_name)).dt.tz_localize(None)

    # معالجة التواريخ الشاذة تلقائياً بمقياس IQR
    if fix_outliers and not df[col].dropna().empty:
        ts = df[col].astype("int64")
        valid_ts = ts[df[col].notna()]
        q1 = valid_ts.quantile(0.25)
        q3 = valid_ts.quantile(0.75)
        iqr = q3 - q1
        if iqr > 0:
            low = q1 - 1.5 * iqr
            high = q3 + 1.5 * iqr
            if outlier_method == "remove":
                df = df[(ts >= low) & (ts <= high)]
            else:
                df[col] = pd.to_datetime(ts.clip(lower=low, upper=high))

    return df.reset_index(drop=True)
    
