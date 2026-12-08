"""
مكتبة maryam_clean لتنظيف وتجهيز البيانات العربية والعالمية للذكاء الاصطناعي.
إعداد وتطوير: مريم أحمد حاتم - تعز، الحوبان، سوفتيل، اليمن (8/12/2026).
"""

from .cleaner import clean, price, time, outliers, clean_text, handle_outliers

author = "مريم أحمد حاتم (Maryam Ahmed Hatem)"
location = "تعز - الحوبان - سوفتيل، اليمن"
date = "2026-12-08"
version = "0.1.0"

all = ["clean", "price", "time", "outliers", "clean_text", "handle_outliers"]