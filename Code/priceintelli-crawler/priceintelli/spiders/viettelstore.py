import re
import scrapy


class IphoneViettelstoreSpider(scrapy.Spider):
    name = "viettelstore"
    collection_name = "iphone_viettelstore"
    allowed_domains = ["viettelstore.vn", "www.viettelstore.vn"]
    start_urls = ["https://viettelstore.vn/dtdd-apple-iphone"]

    custom_settings = {
        "USER_AGENT": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        },
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_DELAY": 1.0,
    }

    def parse(self, response):
        """
        Gọi trực tiếp API nội bộ /Site/_Sys/GetUserControlAsync.aspx của ViettelStore
        (không cần Selenium, nhanh và tương thích hoàn toàn với Scrapy 2.17+).
        """
        yield self._build_page_request(page=1)

    def _build_page_request(self, page: int):
        return scrapy.FormRequest(
            url="https://viettelstore.vn/Site/_Sys/GetUserControlAsync.aspx",
            headers={
                "Referer": "https://viettelstore.vn/dtdd-apple-iphone",
                "X-Requested-With": "XMLHttpRequest",
            },
            formdata={
                "path": "ProductList5Col2026",
                "PaginationVisiable": "0",
                "CatID": "010001",
                "ManID": "1",
                "Tags": "",
                "PageSize": "50",
                "CurrentPage": str(page),
                "SpecOrder": "DangHot",
                "SpecFilter": "",
                "FeatureFilter": "",
                "PriceFrom": "-1",
                "PriceTo": "-1",
                "isHot": "",
            },
            callback=self.parse_product_list,
            meta={"page": page},
            dont_filter=True,
        )

    def parse_product_list(self, response):
        page = response.meta.get("page", 1)
        products = response.css("div.product-info-container")
        count = 0

        for product in products:
            link_tag = product.css("div.product-info > a")
            raw_href = link_tag.attrib.get("href", "") if link_tag else ""
            name = (
                product.css("div.product-name h3::text").get(default="").strip()
                or (link_tag.attrib.get("data-name") if link_tag else "")
                or ""
            ).strip()
            if not name or "iphone" not in name.lower():
                continue

            price = product.css("div.block-box-price div.price::text").get(default="").strip()
            raw_data_price = link_tag.attrib.get("data-price") if link_tag else None
            if not price and raw_data_price:
                try:
                    price = f"{int(float(raw_data_price)):,}đ".replace(",", ".")
                except Exception:
                    price = raw_data_price
            if not price:
                continue

            price_old = product.css("div.block-box-price div.price-old::text").get(default="").strip() or price
            full_url = response.urljoin(raw_href) if raw_href else "https://viettelstore.vn/dtdd-apple-iphone"
            cap_match = re.search(r"(\d+\s*(?:GB|TB))", name, re.IGNORECASE)
            capacity = cap_match.group(1).upper().replace(" ", "") if cap_match else None

            count += 1
            yield {
                "product_id": link_tag.attrib.get("data-id") if link_tag else None,
                "brand_id": link_tag.attrib.get("data-brand") if link_tag else None,
                "name": name,
                "capacity": capacity,
                "price": price,
                "price_old": price_old,
                "original_price": price_old,
                "raw_data_price": raw_data_price,
                "discount_percent": product.css("div.percent-discount-text2::text").get(default="").strip(),
                "product_url": full_url,
                "url": full_url,
                "image_url": product.css("div.product-image img::attr(src)").get(),
                "promotions": product.css("div.product-promotions p.promotion-text::text").get(default="").strip(),
            }

        self.logger.info(f"ViettelStore (trang {page}): Đã thu thập {count} sản phẩm iPhone")

        # Tự động sang trang tiếp theo nếu trang hiện tại đủ 50 sản phẩm
        if len(products) >= 50 and page < 5:
            yield self._build_page_request(page=page + 1)
