import re
import scrapy
from priceintelli.items import TopzoneItem


class TopzoneSpider(scrapy.Spider):
    name = "topzone"
    collection_name = "iphone_topzone"
    allowed_domains = ["topzone.vn", "www.topzone.vn"]
    start_urls = ["https://www.topzone.vn/iphone"]

    custom_settings = {
        "USER_AGENT": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://www.google.com/",
        },
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_DELAY": 1.0,
    }

    def parse(self, response):
        """
        Parse trực tiếp thẻ sản phẩm iPhone trên giao diện mới (Tailwind) của TopZone.
        """
        cards = response.xpath(
            "//li[.//a[contains(@href, '/iphone/iphone')] and .//strong]"
        )
        seen_urls = set()

        for card in cards:
            link_el = card.xpath(".//a[contains(@href, '/iphone/iphone')][1]")
            href = link_el.attrib.get("href", "").strip() if link_el else ""
            if not href:
                continue

            full_url = response.urljoin(href)
            if full_url in seen_urls:
                continue

            # Tên sản phẩm
            name = (
                card.css("p.line-clamp-2::text").get()
                or (link_el.attrib.get("aria-label") if link_el else None)
                or card.css("img::attr(alt)").get()
                or ""
            ).strip()

            if not name or "iphone" not in name.lower():
                continue

            # Giá bán & giá gốc
            price = card.css("strong::text").re_first(r"\d{1,3}(?:\.\d{3})+\s*[₫đ]")
            if not price:
                all_p = card.css("::text").re(r"\d{1,3}(?:\.\d{3})+\s*[₫đ]")
                price = all_p[0] if all_p else None
            if not price:
                continue

            old_price = card.css("del::text, small::text, [class*='line-through']::text").re_first(
                r"\d{1,3}(?:\.\d{3})+\s*[₫đ]"
            ) or price
            discount = card.css("::text").re_first(r"-\d+%")

            cap_match = re.search(r"(\d+\s*(?:GB|TB))", name, re.IGNORECASE)
            capacity = cap_match.group(1).upper().replace(" ", "") if cap_match else "Mặc định"
            image_url = card.css("img::attr(src)").get()

            seen_urls.add(full_url)
            yield TopzoneItem(
                name=name,
                category="iPhone",
                capacity=capacity,
                colour="Mặc định",
                price=price.strip(),
                original_price=old_price.strip(),
                discount_percent=discount,
                currency="VND",
                product_id=None,
                product_code=None,
                image_url=image_url,
                product_url=full_url,
                description=None,
            )

        self.logger.info(f"TopZone: Đã thu thập {len(seen_urls)} sản phẩm iPhone từ {response.url}")
