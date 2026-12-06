"""Documented Pangolinfo endpoints, marketplaces, and fields.

Values here are taken from the public API reference:
https://docs.pangolinfo.com/en-api-reference/amazonApi/product-detail
https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI
https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI
https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search
https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers
"""

API_BASE = "https://scrapeapi.pangolinfo.com"
SCRAPE_PATH = "/api/v1/scrape"
FOLLOW_SELLER_PATH = "/api/v1/scrape/follow-seller"

# Product detail, follow seller, keyword, and best sellers each document these 13.
SCRAPER_SITES = (
    "amz_us",
    "amz_de",
    "amz_uk",
    "amz_jp",
    "amz_fr",
    "amz_it",
    "amz_es",
    "amz_ca",
    "amz_au",
    "amz_mx",
    "amz_sa",
    "amz_ae",
    "amz_br",
)

# Example ZIP codes published on the product-detail page. The API accepts a
# marketplace-matching code; this list is illustrative, not a closed set.
EXAMPLE_ZIPCODES = {
    "amz_us": ("10041", "90001", "60601", "84104"),
    "amz_uk": ("W1S 3AS", "EH15 1LR", "M13 9PL", "M2 5BQ"),
    "amz_ca": ("M4C 4Y4", "V6E 1N2", "H3G 2K8", "T2R 0G5"),
    "amz_de": ("80331", "10115", "20095", "60306"),
    "amz_fr": ("75000", "69001", "06000", "13000"),
    "amz_jp": ("100-0004", "060-8588", "163-8001", "900-8570"),
    "amz_it": ("20019", "50121", "00042", "30100"),
    "amz_es": ("41001", "28001", "08001", "46001"),
    "amz_au": ("2000_SYDNEY", "3000_MELBOURNE"),
    "amz_mx": ("01000", "55000"),
    "amz_sa": ("Riyadh_الرياض", "Jeddah_جدة"),
    "amz_ae": ("Abu Dhabi_ADCO Compound", "Ajman_Aamra"),
    "amz_br": ("03001-000", "20031-000"),
}

REVIEW_STAR_FILTERS = (
    "all_stars",
    "one_star",
    "two_star",
    "three_star",
    "four_star",
    "five_star",
    "positive",
    "critical",
)
REVIEW_SORTS = ("recent", "helpful")
REVIEW_FORMAT_TYPES = ("all_formats", "current_format")
REVIEW_MEDIA_TYPES = ("all_contents", "media_reviews_only")

# Stop the run. Retrying will not succeed until the account changes.
ABORT_CODES = {1004, 3003, 2001, 2005, 2007, 2009}

# Documented as temporary. The client may retry these once. 9204 and 9206
# are not in this set: the docs say not to automatically retry them.
RETRY_CODES = {9101, 9200}

# Product-detail fields this monitor stores and can diff. Names match the
# product-detail reference. bestSellersRankItems is present in the official
# response example (link + text) alongside the bestSellersRank string.
PRODUCT_FIELDS = (
    "asin",
    "title",
    "price",
    "strikethroughPrice",
    "star",
    "rating",
    "brand",
    "seller",
    "shipper",
    "delivery",
    "inStock",
    "followSeller",
    "sales",
    "ratingDistribution",
    "category_name",
    "parentAsin",
    "bestSellersRank",
    "bestSellersRankItems",
)

FOLLOW_SELLER_FIELDS = (
    "options",
    "price",
    "delivery",
    "shipsFrom",
    "soldBy",
    "hasSoldByLink",
    "isFeatured",
)

# Kept small on purpose: review body, author name, and avatar are not stored.
REVIEW_FIELDS = ("reviewId", "star", "title", "date", "purchased")
