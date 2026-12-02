CHÚ BỘ ĐỘI EA V15.4 — 7 PHƯƠNG PHÁP / TRADINGVIEW

Cập nhật trên iPhone (dùng lại GitHub + Render đang có):
1. Tải và giải nén ZIP trong ứng dụng Tệp.
2. Mở kho GitHub cũ Chu-Bo-Doi-EA.- bằng Safari; Add file > Upload files.
3. Chọn các FILE bên trong thư mục giải nén (không tải nguyên ZIP), để Dockerfile, bot.py, journals.py, strategies.py, dashboard.html ở thư mục gốc của repository. Commit changes. Có thể xóa spiders.py và các test V13 cũ; Dockerfile mới không dùng chúng.
4. Giữ các Environment Variables hiện có trên Render. Nếu dùng Twelve Data: DATA_SOURCE=twelvedata, TWELVEDATA_API_KEY=<key riêng>, SINGLE_PORT=1, DASHBOARD_USER=admin, DASHBOARD_PASSWORD=<mật khẩu >=16 ký tự>. Không đưa key/mật khẩu lên GitHub.
5. Render > dịch vụ chu-bo-doi-ea > Manual Deploy > Deploy latest commit. Giữ Docker runtime, Health Check Path /health. Nếu tự deploy thì không cần thao tác Manual Deploy.
6. Kiểm tra https://chu-bo-doi-ea.onrender.com/health: version 15.4, status ok. Sau đó mở đường dẫn gốc và đăng nhập. Tải lại Safari nếu còn giao diện cũ. Safari > Chia sẻ > Thêm vào màn hình chính.

Biểu đồ: TradingView Advanced Chart chính thức, mặc định M5; chọn khung trong widget. Biểu đồ không cấp dữ liệu OHLC cho bộ phân tích. Dữ liệu có thể khác Twelve Data hoặc trễ theo quyền truy cập nguồn. Nếu muốn xem chart, cần Internet.

TỐC ĐỘ MỚI
- Máy chủ tính lại 7 phương pháp trên cache mỗi 5 giây. Giao diện cập nhật mỗi 5 giây; bộ gửi Telegram vẫn kiểm tra hàng đợi mỗi 2 giây. Không gọi API thị trường mỗi 5 giây.
- Twelve Data mặc định tải nến M1 đã đóng mỗi 60 giây (1 request/lượt, 1500 nến). M5 và M15 tổng hợp từ các nhóm nến đầy đủ; không dùng nến M5 đang hình thành. TradingView widget chỉ để xem biểu đồ.
- Khi nến M5 đóng: giữ bộ lọc cũ. Giữa các nến M5: sử dụng bối cảnh M5/M15 đã đóng, M1 mới nhất cho SMC/VWAP và yêu cầu nến M1 cùng chiều. Entry lấy giá đóng M1, SL = 1,5 ATR M5 (vàng tối thiểu 0,5 USD); TP1/2/3 = 1R/2R/3R. Không gửi lại cùng một nến; tối đa 1 cảnh báo/mã mỗi 60 giây theo thời điểm nến. Không đảm bảo có lệnh mỗi phút.
- Tối thiểu 2/7 phương pháp cùng hướng, không phiếu đối lập, dữ liệu mới và liên tục. Không bắt buộc 50 mẫu hay 65% TP1 lịch sử. 7 phương pháp: EMA Trend Pullback M5; SMC + ICT M1/M5/M15; VWAP Scalping M1/M5 (cần volume và đủ phiên UTC); Bollinger Bands + RSI M5; Breakout + Retest M5; Price Action M5; Supertrend + ADX M5. Thiếu dữ liệu => N/A. Dữ liệu M1 quá 120 giây => dừng tín hiệu hiện hành.
- Cảnh báo giữa các nến M5 được lưu riêng trong nhật ký EA và gửi Telegram, không tính vào thống kê TP1 hay tài khoản ảo M5 để tránh trộn hai kiểu vào lệnh. USD mô phỏng trước phí; rủi ro tham chiếu 50 USD/lệnh trong sổ phương pháp. Không kết nối sàn.

HẠN MỨC DỮ LIỆU
- DATA_INTERVAL_SECONDS=60 (mặc định); DATA_DAILY_LIMIT=700 (giới hạn bảo vệ do app đặt, không phải cam kết gói Twelve Data). Một ngày quét liên tục cần khoảng 1.440 lượt, chưa tính chuyển mã/khởi động lại. Với 700 lượt, tối đa khoảng 11 giờ 40 phút quét một mã trước khi hết hạn mức; bot dừng lấy dữ liệu và báo lỗi hạn mức, không tạo lệnh giả. Chỉ tăng DATA_DAILY_LIMIT khi gói dữ liệu cho phép. Có thể đặt DATA_INTERVAL_SECONDS=300 để tiết kiệm, nhưng khi đó không có nến mới mỗi phút. Chỉ quét một mã đang chọn (ưu tiên mã có vị thế ảo), không quét đồng thời 30 mã.
- TradingView webhook cũ vẫn nhận nến M5 đóng mỗi 5 phút; không có cảnh báo mới mỗi phút ở chế độ này. Muốn tốc độ M1 dùng DATA_SOURCE=twelvedata và quyền dữ liệu M1 phù hợp.
- /health trả analysis_interval_seconds=5, alert_cooldown_seconds=60, source_candle_interval_seconds=60 (Twelve Data mặc định) hoặc 300 (webhook M5 / chế độ tiết kiệm).

V15.4 dùng cùng cơ sở dữ liệu với V15, không chủ động xóa lịch sử; dữ liệu trên Render Free có thể mất khi deploy. Không tạo số liệu giả. Tín hiệu có thể phát trước khi đủ mẫu lịch sử. Render Free có thể ngủ, mất dữ liệu lưu cục bộ khi khởi động lại/deploy; không bảo đảm chạy 24/24. Muốn lịch sử bền vững cần máy chủ có lưu trữ phù hợp. Telegram giữ TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID nếu đã cấu hình. Webhook Pine vẫn dùng giao thức 11.0 tương thích nguồn cũ; chỉ dùng khi DATA_SOURCE=tradingview, token riêng >=32 ký tự, BOT_SYMBOL khớp mã và alert M5. Pine chưa biên dịch trên TradingView.

Kiểm thử tại chỗ: python -m unittest discover -v (24 bài, gồm toàn bộ 16.384 tổ hợp phiếu). Chưa kiểm thử Render, Safari thật hoặc dữ liệu thị trường trực tiếp.
