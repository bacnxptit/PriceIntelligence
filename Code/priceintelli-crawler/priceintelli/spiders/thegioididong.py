import re
import scrapy


class IphoneTgddSpider(scrapy.Spider):
    name = "thegioididong"
    collection_name = "iphone_thegioididong"
    allowed_domains = ["www.thegioididong.com", "thegioididong.com"]
    start_urls = ["https://www.thegioididong.com/dtdd-apple-iphone"]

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
        Parse trực tiếp danh sách thẻ sản phẩm iPhone trên giao diện mới (Tailwind) của Thế Giới Di Động.
        """
        # Mỗi thẻ sản phẩm có link <a href="/dtdd/iphone-..." title="iPhone ...">
        title_links = response.xpath("//a[contains(@href, '/dtdd/iphone') and @title]")
        seen_urls = set()

        for a in title_links:
            href = a.attrib.get("href", "").strip()
            name = a.attrib.get("title", "").strip()
            if not href or not name or "iphone" not in name.lower():
                continue

            full_url = response.urljoin(href)
            if full_url in seen_urls:
                continue

            # Lấy khối card cha chứa cả tên và giá
            card = a.xpath("ancestor::div[contains(@class, 'flex-col')][2]")
            if not card:
                card = a.xpath("ancestor::li[1]")
            if not card:
                card = a.xpath("..")

            # Lấy giá bán hiện tại và giá gốc (nếu có)
            card_texts = card.css("::text").getall()
            prices = [
                m.group(0).strip()
                for t in card_texts
                for m in re.finditer(r"\d{1,3}(?:\.\d{3})+\s*[đ₫]", t)
            ]
            price = card.css("a[class*='text-red'] span::text, strong::text").re_first(
                r"\d{1,3}(?:\.\d{3})+\s*[đ₫]"
            )
            if not price and prices:
                price = prices[0]

            if not price:
                continue

            original_price = card.css("del::text, [class*='line-through']::text").re_first(
                r"\d{1,3}(?:\.\d{3})+\s*[đ₫]"
            )
            if not original_price:
                original_price = prices[1] if len(prices) > 1 and prices[1] != price else price

            # Dung lượng
            cap_match = re.search(r"(\d+\s*(?:GB|TB))", name, re.IGNORECASE)
            capacity = cap_match.group(1).upper().replace(" ", "") if cap_match else "Mac dinh"

            # Đánh giá
            rating_text = card.css("a[aria-label*='Đánh giá'] ::text").getall()
            rating_joined = " ".join(t.strip() for t in rating_text if t.strip())
            rating_match = re.search(r"\b([1-5](?:[.,]\d)?)\b", rating_joined)
            average_rating = rating_match.group(1).replace(",", ".") if rating_match else None

            seen_urls.add(full_url)
            yield {
                "name": name,
                "capacity": capacity,
                "colour": "Mac dinh",
                "price": price,
                "original_price": original_price,
                "average_rating": average_rating,
                "link": full_url,
                "url": full_url,
            }

        self.logger.info(f"TGDD: Đã thu thập {len(seen_urls)} sản phẩm iPhone từ {response.url}")
