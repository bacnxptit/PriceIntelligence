import re
import scrapy


class IphoneHoanghamobileSpider(scrapy.Spider):
    name = "hoanghamobile"
    collection_name = "iphone_hoanghamobile"
    allowed_domains = ["hoanghamobile.com"]
    start_urls = ["https://hoanghamobile.com/dien-thoai-di-dong/iphone"]

    custom_settings = {
        "USER_AGENT": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://hoanghamobile.com/",
        },
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_DELAY": 1.0,
    }

    def parse(self, response):
        """
        Parse trực tiếp danh sách sản phẩm iPhone trên giao diện mới của Hoàng Hà Mobile
        sử dụng các thuộc tính chuẩn data-category-product / data-product-*.
        """
        products = response.css("article[data-category-product]")
        count = 0

        for product in products:
            name = (
                (product.css("div.mt-3 a[data-product-detail-link]::text").get() or "").strip()
                or (product.css("a[data-product-detail-link]::attr(aria-label)").get() or "").strip()
                or (product.css("img[data-product-image]::attr(alt)").get() or "").strip()
            )
            if not name or "iphone" not in name.lower():
                continue

            href = product.css("a[data-product-detail-link]::attr(href)").get()
            price = product.css("[data-product-price]::text").get()
            original_price = product.css("[data-product-last-price]::text").get()
            discount = product.css("[data-product-discount]::text").get()
            image_url = product.css("img[data-product-image]::attr(src)").get()

            if not price:
                continue

            cap_match = re.search(r"(\d+\s*(?:GB|TB))", name, re.IGNORECASE)
            capacity = cap_match.group(1).upper().replace(" ", "") if cap_match else None

            count += 1
            yield {
                "product_id": product.attrib.get("data-product-id"),
                "name": name,
                "capacity": capacity,
                "price": price.strip(),
                "original_price": original_price.strip() if original_price else price.strip(),
                "discount": discount.strip() if discount else None,
                "product_url": response.urljoin(href) if href else response.url,
                "url": response.urljoin(href) if href else response.url,
                "image_url": response.urljoin(image_url) if image_url else None,
            }

        self.logger.info(f"Hoàng Hà Mobile: Đã thu thập {count} sản phẩm iPhone từ {response.url}")

        # Phân trang nếu có link trang kế tiếp
        next_page = response.css("a[rel='next']::attr(href), a[aria-label*='Sau']::attr(href)").get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)
