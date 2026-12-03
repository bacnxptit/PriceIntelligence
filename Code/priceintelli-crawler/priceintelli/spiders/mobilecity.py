import re
import scrapy


class IphoneMobilecitySpider(scrapy.Spider):
    name = "mobilecity"
    collection_name = "iphone_mobilecity"
    allowed_domains = ["mobilecity.vn"]
    start_urls = ["https://mobilecity.vn/dien-thoai-iphone-chinh-hang-vna"]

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
        Parse trực tiếp danh sách div.product-list-item từ HTML tĩnh của MobileCity
        (không cần Selenium, tương thích hoàn toàn với Scrapy 2.17+).
        """
        product_items = response.css("div.product-list-item")
        count = 0

        for it in product_items:
            name = (it.css("div.product-item-left p.name a::text").get() or "").strip()
            if not name or "iphone" not in name.lower():
                continue

            raw_url = it.css("div.product-item-left p.name a::attr(href)").get() or ""
            price = (it.css("div.product-item-left p.price::text").get() or "").strip()
            if not price:
                continue

            full_url = response.urljoin(raw_url) if raw_url else response.url
            image_url = (
                it.css("div.product-item-image img::attr(data-original)").get()
                or it.css("div.product-item-image img::attr(src)").get()
            )
            badge = (it.css("div.hot-and-new span::text").get() or "").strip() or None
            cap_match = re.search(r"(\d+\s*(?:GB|TB))", name, re.IGNORECASE)
            capacity = cap_match.group(1).upper().replace(" ", "") if cap_match else None

            count += 1
            yield {
                "name": name,
                "capacity": capacity,
                "price": price,
                "original_price": price,
                "badge": badge,
                "product_url": full_url,
                "url": full_url,
                "image_url": image_url,
            }

        self.logger.info(f"MobileCity: Đã thu thập {count} sản phẩm iPhone từ {response.url}")
