CHÚ BỘ ĐỘI EA V15.5 — 7 PHƯƠNG PHÁP / M1 M5 M15 M30

Cập nhật trên iPhone (dùng lại GitHub + Render đang có):
1. Tải và giải nén ZIP trong ứng dụng Tệp.
2. Mở kho GitHub cũ Chu-Bo-Doi-EA.- bằng Safari; Add file > Upload files.
3. Chọn các FILE bên trong thư mục giải nén (không tải nguyên ZIP), để Dockerfile, bot.py, journals.py, strategies.py, dashboard.html ở thư mục gốc của repository. Commit changes. Có thể xóa spiders.py và các test V13 cũ; Dockerfile mới không dùng chúng.
4. Giữ các Environment Variables hiện có trên Render. Nếu dùng Twelve Data: DATA_SOURCE=twelvedata, TWELVEDATA_API_KEY=<key riêng>, SINGLE_PORT=1, DASHBOARD_USER=admin, DASHBOARD_PASSWORD=<mật khẩu >=16 ký tự>. Không đưa key/mật khẩu lên GitHub.
5. Render > dịch vụ chu-bo-doi-ea > Manual Deploy > Deploy latest commit. Giữ Docker runtime, Health Check Path /health. Nếu tự deploy thì không cần thao tác Manual Deploy.
6. Kiểm tra https://chu-bo-doi-ea.onrender.com/health: version 15.5, status ok. Sau đó mở đường dẫn gốc và đăng nhập. Tải lại Safari nếu còn giao diện cũ. Safari > Chia sẻ > Thêm vào màn hình chính.

Biểu đồ: TradingView Advanced Chart chính thức, mặc định M5; chọn khung trong widget. Biểu đồ không cấp dữ liệu OHLC cho bộ phân tích. Dữ liệu có thể khác Twelve Data hoặc trễ theo quyền truy cập nguồn. Nếu muốn xem chart, cần Internet.

TỐC ĐỘ VÀ ĐIỀU KIỆN V15.5
- Tính lại 7 phương pháp trên 4 khung M1, M5, M15, M30 mỗi 5 giây. Mỗi phương pháp có tối đa 1 phiếu: ưu tiên hướng chiếm đa số trong 4 khung; nếu hòa thì WAIT. Sau đó tổng hợp 7 phiếu, tối thiểu 1 phiếu, BUY > SELL hoặc SELL > BUY; nếu hòa thì WAIT. Không yêu cầu nến M1 cùng chiều với tín hiệu nữa. Supertrend ADX tối thiểu 18. Các bộ lọc kỹ thuật khác vẫn được áp dụng. Không tạo tín hiệu nếu tất cả WAIT/N/A.
- Twelve Data tải 3000 nến M1 đã đóng mỗi 60 giây (mặc định), tổng hợp M5/M15/M30 từ nhóm đầy đủ. Thiếu lịch sử (60 nến/khung và 30 nến gần nhất liên tục) thì khung đó N/A; VWAP còn cần volume và phiên UTC đầy đủ. Tính lại trên cache, không phải giá tick 5 giây. M1 quá 120 giây thì dừng tín hiệu hiện hành. Dữ liệu gián đoạn vẫn có thể chặn lệnh. Radar giữ vùng giá M5.
- 7 phương pháp: EMA Trend Pullback; SMC + ICT (ước lượng sweep/BOS/FVG từ OHLC); VWAP Scalping; Bollinger Bands + RSI; Breakout + Retest; Price Action; Supertrend + ADX. Mỗi phương pháp có chi tiết BUY/SELL/WAIT/N/A theo 4 khung.
- Entry theo nến M1 mới nhất ở giữa các nến M5, hoặc nến M5 vừa đóng khi trùng thời điểm. SL=1,5 ATR M5 (vàng tối thiểu 0,5 USD); TP1/2/3=1R/2R/3R. Chống lặp cùng nến, cách tối thiểu 60 giây/mã theo timestamp nến; cùng tín hiệu khung lớn có thể xuất hiện lại ở phút sau. Không bảo đảm có lệnh mỗi phút. Lịch sử TP1 chỉ tham khảo, không dùng ngưỡng 50 mẫu/65% để chặn tín hiệu.
- Giữ avatar, radar và giao diện cũ. Bật đọc lệnh tự động một lần để lưu tùy chọn trong trình duyệt; iOS vẫn có thể yêu cầu thao tác chạm để cho phép âm thanh, nhất là khi mở lại app. Khi khóa màn hình, dùng Telegram thay vì phụ thuộc giọng nói trình duyệt.
- Cảnh báo giữa các nến M5 chỉ ghi vào nhật ký cảnh báo, không tính vào thống kê TP1 hay sổ giao dịch ảo M5. V15.5 dùng DB nhật ký tín hiệu riêng (v155_) để không trộn thống kê chiến lược cũ; không xóa DB V15.4. Tài khoản paper_v15 giữ nguyên nếu ổ đĩa còn dữ liệu. Thống kê chiến lược mới bắt đầu lại.

HẠN MỨC VÀ TRIỂN KHAI
- DATA_INTERVAL_SECONDS=60, DATA_DAILY_LIMIT=700 mặc định. Một mã quét mỗi phút cần khoảng 1440 lượt/24h; 700 lượt tương đương 11h40 phút. Có thể đổi DATA_INTERVAL_SECONDS=300 để tiết kiệm; chỉ nâng hạn mức nếu gói dữ liệu hỗ trợ. Không đổi API key, không cần thêm webhook nếu đang dùng Twelve Data. Chỉ quét mã đang chọn hoặc mã có vị thế mô phỏng.
- TradingView widget chỉ hiển thị chart. Webhook V11 tương thích cũ gửi M5 và intrabar M1 mỗi 5 phút, cần tích lũy đủ lịch sử cho các khung lớn; không bảo đảm dữ liệu M30 ngay. Với nguồn Twelve Data hiện tại của bạn không cần cài Pine.
- Render Free có thể ngủ, mất DB khi deploy. Không đảm bảo chạy 24/24. Telegram phải có TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID hợp lệ; trạng thái telegram_enabled=false nghĩa là chưa cấu hình đủ.
- Kiểm tra /health: version=15.5, min_methods=1, timeframes=M1/M5/M15/M30. Kiểm tra /api/state: analysis.signal.votes, analysis.values, current_scan, feed_ok và feed_status. Không đưa thông tin đăng nhập lên GitHub.
- Kiểm thử cục bộ: python -m unittest discover -v (28 bài, bao gồm 16384 tổ hợp phiếu và kiểm tra bốn khung). Chưa thử API thật, Render hoặc âm thanh trên iPhone. Chỉ dùng tín hiệu mô phỏng, không đặt lệnh thật. Nới bộ lọc có thể tăng nhiễu và thua lỗ.
