CHÚ BỘ ĐỘI EA V14 — 3 PHƯƠNG PHÁP / TRADINGVIEW

Cập nhật trên iPhone (dùng lại GitHub + Render đang có):
1. Tải và giải nén ZIP trong ứng dụng Tệp.
2. Mở kho GitHub cũ Chu-Bo-Doi-EA.- bằng Safari; Add file > Upload files.
3. Chọn các FILE bên trong thư mục giải nén (không tải nguyên ZIP), để Dockerfile, bot.py, journals.py, strategies.py, dashboard.html ở thư mục gốc của repository. Commit changes. Có thể xóa spiders.py và các test V13 cũ; Dockerfile mới không dùng chúng.
4. Giữ các Environment Variables hiện có trên Render. Nếu dùng Twelve Data: DATA_SOURCE=twelvedata, TWELVEDATA_API_KEY=<key riêng>, SINGLE_PORT=1, DASHBOARD_USER=admin, DASHBOARD_PASSWORD=<mật khẩu >=16 ký tự>. Không đưa key/mật khẩu lên GitHub.
5. Render > dịch vụ chu-bo-doi-ea > Manual Deploy > Deploy latest commit. Giữ Docker runtime, Health Check Path /health. Nếu tự deploy thì không cần thao tác Manual Deploy.
6. Kiểm tra https://chu-bo-doi-ea.onrender.com/health: version 14.0, status ok. Sau đó mở đường dẫn gốc và đăng nhập. Tải lại Safari nếu còn giao diện cũ. Safari > Chia sẻ > Thêm vào màn hình chính.

Biểu đồ: TradingView Advanced Chart chính thức, mặc định M5; chọn khung trong widget. Biểu đồ không cấp dữ liệu OHLC cho bộ phân tích. Dữ liệu có thể khác Twelve Data hoặc trễ theo quyền truy cập nguồn. Nếu muốn xem chart, cần Internet.

Bộ lọc: 2/3 phương pháp cùng hướng, không phiếu đối lập; ít nhất hai phương pháp có >=50 mẫu lịch sử TP1 trước SL, >=65%, cận dưới Wilson >50%, cùng mã và hướng. Không bảo đảm tỷ lệ thắng tương lai. MACD(12,26,9) + EMA20/50 M5; Price Action M5; SMC/ICT theo cấu trúc M1/M15 và sweep/BOS/FVG M5. Thiếu dữ liệu => N/A. Tín hiệu trên nến đã đóng, quét mỗi 5 phút, một mã mỗi lượt. SL 1,5 ATR, TP 1R/2R/3R. USD mô phỏng trước phí, rủi ro tham chiếu 50 USD/lệnh cho sổ phương pháp; không kết nối sàn.

V14 dùng cơ sở dữ liệu mới để không trộn kết quả V13 và V14. Thống kê bắt đầu lại; chờ đủ mẫu có thể lâu, không hạ ngưỡng hoặc tạo số liệu giả. Render Free có thể ngủ, mất dữ liệu lưu cục bộ khi khởi động lại/deploy; không bảo đảm chạy 24/24. Muốn lịch sử bền vững cần máy chủ có lưu trữ phù hợp. Telegram giữ TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID nếu đã cấu hình. Webhook Pine vẫn dùng giao thức 11.0 tương thích nguồn cũ; chỉ dùng khi DATA_SOURCE=tradingview, token riêng >=32 ký tự, BOT_SYMBOL khớp mã và alert M5. Pine chưa biên dịch trên TradingView.

Kiểm thử tại chỗ: python -m unittest discover -v (16 bài ở gói V14). Chưa kiểm thử Render, Safari thật hoặc dữ liệu thị trường trực tiếp.
