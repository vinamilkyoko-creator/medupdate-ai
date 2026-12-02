MedUpdate AI V5.0 — bản tích hợp thử nghiệm
1. Sao lưu JSON từ ứng dụng hiện tại; giữ nguyên file V4.0 để quay lại.
2. Upload medupdate-v5.0.html, check_updates.py, daily_briefing.py, manifest.webmanifest và index.html vào thư mục gốc repository. Không upload README nếu không cần.
3. Thay nội dung .github/workflows/update.yml bằng file tương ứng trong ZIP. Giữ nguyên các secrets, Worker, D1, icons, OneSignalSDKWorker.js, feed.json, seen_articles.json, guidelines.json, guideline_seen.json, notification_settings.json và briefings.json hiện có.
4. Chạy workflow thủ công. Mở medupdate-v5.0.html, kiểm tra hệ thống, Cloud AI, PubMed, đồng bộ và thông báo. Không tải xuống cloud nếu chưa sao lưu.
5. Nếu lỗi giao diện, quay lại medupdate-v4.0.html; có thể khôi phục index/manifest và workflow từ commit trước.
Giới hạn: chưa kiểm thử trực tuyến; không dùng làm hệ thống quyết định điều trị độc lập. Push bản tin AI mặc định tắt. Watchlist chỉ lọc feed cục bộ.
