import re
import scrapy


class CellphonesSpider(scrapy.Spider):
    name = "cellphones"
    collection_name = "iphone_cellphones"
    allowed_domains = ["cellphones.com.vn"]
    start_urls = ["https://cellphones.com.vn/mobile/apple.html"]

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
        Parse trực tiếp thẻ div.product-item từ SSR HTML của CellphoneS
        (không cần Selenium, tương thích hoàn toàn với Scrapy 2.17+).
        """
        product_items = response.css("div.product-item")
        count = 0

        for p in product_items:
            name = (
                p.css("h3::attr(title)").get()
                or p.css("h3::text").get()
                or p.css(".product__name h3::text, .product__name::text").get()
                or ""
            ).strip()
            if not name or "iphone" not in name.lower():
                continue

            # Giá bán (Tailwind mới: p.text-primary-600 hoặc fallback regex)
            price_sale = (
                p.css("p[class*='text-primary']::text, .product__price--show::text").re_first(
                    r"\d{1,3}(?:\.\d{3})+\s*[đ₫]"
                )
            )
            if not price_sale:
                all_p = p.css("::text").re(r"\d{1,3}(?:\.\d{3})+\s*[đ₫]")
                price_sale = all_p[0] if all_p else None
            if not price_sale:
                continue

            price_original = (
                p.css("[class*='line-through']::text, .product__price--through::text, del::text").re_first(
                    r"\d{1,3}(?:\.\d{3})+\s*[đ₫]"
                )
                or price_sale
            )

            raw_url = p.css("a[href]::attr(href)").get() or ""
            full_url = response.urljoin(raw_url) if raw_url else response.url

            cap_match = re.search(r"(\d+\s*(?:GB|TB))", name, re.IGNORECASE)
            capacity = cap_match.group(1).upper().replace(" ", "") if cap_match else None

            count += 1
            yield {
                "name": name,
                "capacity": capacity,
                "price_sale": price_sale.strip(),
                "price": price_sale.strip(),
                "price_original": price_original.strip(),
                "url": full_url,
                "product_url": full_url,
            }

        self.logger.info(f"CellphoneS: Đã thu thập {count} sản phẩm iPhone từ {response.url}")
