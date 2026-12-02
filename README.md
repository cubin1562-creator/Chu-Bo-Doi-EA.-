CHÚ BỘ ĐỘI EA V15.2 — 7 PHƯƠNG PHÁP / TRADINGVIEW

Cập nhật trên iPhone (dùng lại GitHub + Render đang có):
1. Tải và giải nén ZIP trong ứng dụng Tệp.
2. Mở kho GitHub cũ Chu-Bo-Doi-EA.- bằng Safari; Add file > Upload files.
3. Chọn các FILE bên trong thư mục giải nén (không tải nguyên ZIP), để Dockerfile, bot.py, journals.py, strategies.py, dashboard.html ở thư mục gốc của repository. Commit changes. Có thể xóa spiders.py và các test V13 cũ; Dockerfile mới không dùng chúng.
4. Giữ các Environment Variables hiện có trên Render. Nếu dùng Twelve Data: DATA_SOURCE=twelvedata, TWELVEDATA_API_KEY=<key riêng>, SINGLE_PORT=1, DASHBOARD_USER=admin, DASHBOARD_PASSWORD=<mật khẩu >=16 ký tự>. Không đưa key/mật khẩu lên GitHub.
5. Render > dịch vụ chu-bo-doi-ea > Manual Deploy > Deploy latest commit. Giữ Docker runtime, Health Check Path /health. Nếu tự deploy thì không cần thao tác Manual Deploy.
6. Kiểm tra https://chu-bo-doi-ea.onrender.com/health: version 15.2, status ok. Sau đó mở đường dẫn gốc và đăng nhập. Tải lại Safari nếu còn giao diện cũ. Safari > Chia sẻ > Thêm vào màn hình chính.

Biểu đồ: TradingView Advanced Chart chính thức, mặc định M5; chọn khung trong widget. Biểu đồ không cấp dữ liệu OHLC cho bộ phân tích. Dữ liệu có thể khác Twelve Data hoặc trễ theo quyền truy cập nguồn. Nếu muốn xem chart, cần Internet.

Bộ lọc: ít nhất 2/7 phương pháp cùng hướng, không phiếu đối lập. Không bắt buộc 50 mẫu hay 65% TP1 lịch sử; chỉ dùng để tham khảo/xếp hạng. Giữ chống lặp 5 phút/mã (tối đa một cảnh báo cho mỗi nến M5 đóng; không ép tạo lệnh nếu chưa đủ điều kiện) và lọc dữ liệu gián đoạn. 7 phương pháp: EMA Trend Pullback M5 (EMA20/50); SMC + ICT M1/M5/M15 (sweep/BOS/FVG); VWAP Scalping M1/M5 (volume nguồn, đủ phiên UTC); Bollinger Bands + RSI M5 (BB20/2, RSI14 30/70, ADX<25); Breakout + Retest M5; Price Action M5; Supertrend + ADX M5 (10/3, ADX14 >=25). Thiếu dữ liệu => N/A. Tải nến đã đóng từ Twelve Data mỗi 5 phút (M1/M5); tính lại 7 phương pháp trên dữ liệu nến lưu trong RAM mỗi 5 giây, kể cả khi iPhone khóa màn hình nếu Render còn chạy. Radar hiển thị thời gian phân tích gần nhất. TradingView webhook cập nhật dữ liệu khi nến M5 đóng. Giá và tín hiệu không đổi giữa các lượt nếu nến không đổi. Không gọi API mỗi 5 giây, không phân tích tick trực tiếp, không ghi thêm lệnh/nhật ký nến trùng. SL 1,5 ATR; TP 1R/2R/3R. USD mô phỏng trước phí, rủi ro tham chiếu 50 USD/lệnh cho sổ phương pháp; không kết nối sàn.

V15.2 dùng cùng cơ sở dữ liệu với V15, không chủ động xóa lịch sử; dữ liệu trên Render Free có thể mất khi deploy. Không tạo số liệu giả. Tín hiệu có thể phát trước khi đủ mẫu lịch sử. Render Free có thể ngủ, mất dữ liệu lưu cục bộ khi khởi động lại/deploy; không bảo đảm chạy 24/24. Muốn lịch sử bền vững cần máy chủ có lưu trữ phù hợp. Telegram giữ TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID nếu đã cấu hình. Webhook Pine vẫn dùng giao thức 11.0 tương thích nguồn cũ; chỉ dùng khi DATA_SOURCE=tradingview, token riêng >=32 ký tự, BOT_SYMBOL khớp mã và alert M5. Pine chưa biên dịch trên TradingView.

Kiểm thử tại chỗ: python -m unittest discover -v (17 bài, gồm toàn bộ 16.384 tổ hợp phiếu). Chưa kiểm thử Render, Safari thật hoặc dữ liệu thị trường trực tiếp.
