# Bài làm Ngày 27 · FinOps

Họ tên: Nguyễn Huy Thứ
Mã sinh viên: 2A202603356

> Trả lời ngắn gọn, dẫn số liệu bạn chạy được. Câu hỏi đầy đủ nằm trong README của từng bài.
>
> Kết quả: `pytest -q` → **55 passed**. Output từng bài nằm trong `results/`; deliverable Lab 27:
> cost ledger `results/ex01_cost_ledger.txt`, router Pareto `pareto.csv` + `pareto.png`,
> showback `showback.md`, gate pass/fail `results/ex07_gate.txt`. Số phụ trợ trong `results/extra_analysis.txt`.

## Bài 1 · Unit economics

Request RAG (8,200 in + 500 out, Sonnet 5.5): **$0.0214**, khớp slide.

| Cấu hình | $/call | Model | Tool | Human escalation | Tổng (100 ticket) | Resolved | **$/resolved ticket** |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · Sonnet, 3 call, 92% resolved | $0.0100 | $3.00 | $0.20 | $12.00 | $15.20 | 92 | **$0.1652** |
| B · Haiku, 4 call, 70% resolved | $0.0005 | $0.20 | $0.20 | $45.00 | $45.40 | 70 | **$0.6486** |

1. B rẻ hơn A **20×** per call ($0.0005 so với $0.0100), nhưng đắt hơn **3.93×** per resolved ticket ($0.6486 so với $0.1652).
   Term chiếm phần lớn cost của B là **human escalation**: 30 ticket × $1.50 = $45.00, tức **99.1%** tổng cost. Model chỉ chiếm $0.20.
2. Gọi h là cost escalation mỗi ticket. Cho hai bên bằng nhau: (3.2 + 8h)/92 = (0.4 + 30h)/70, suy ra **h ≈ $0.085/ticket**
   (kiểm lại: cả A và B đều ra $0.0422/resolved). Chỉ khi một lần escalate sang người rẻ hơn khoảng 8.5 cent thì Haiku mới hoà.
   Trên thực tế, một ticket do người xử lý tốn vài đô, nên A thắng rõ ràng.
3. "Requests served" và "per token" chỉ đo **đầu vào**, không đo **kết quả**. Model rẻ per token có thể cần nhiều call hơn (retry, loop dài hơn)
   và giải quyết ít ticket hơn, đẩy chi phí sang chỗ khác (nhân viên CSKH, khách bỏ đi). Dashboard per token có thể báo "giảm 95%"
   trong khi tổng chi phí phục vụ khách tăng gần 3×. Số nên theo dõi là **cost per resolved ticket**, gồm cả tool và human cost.

## Bài 2 · Visibility & attribution

Showback (chỉ prod, tổng $0.3237): acme $0.1320 (40.8%), lawfirm $0.1160 (35.8%), startup_x $0.0487 (15.1%), `(untagged)` $0.0270 (8.3%).
Log thiếu tag bắt buộc: req-007 (thiếu `user_id`), req-008 (thiếu `feature`). `untagged_share` = **5.8%** spend prod.

1. Report trả lời **acme** ($0.132, 40.8%). Nhưng phần `(untagged)` theo tenant là $0.027 (req-012: không có tag tenant và `team_id = null`),
   **lớn hơn khoảng cách giữa acme và lawfirm** ($0.016). Nếu $0.027 này thuộc lawfirm thì lawfirm thành $0.143 và vượt acme.
   Vì vậy câu trả lời trung thực là "acme, *với điều kiện* 8.3% spend chưa gắn tenant không làm đảo thứ hạng". Ngoài ra req-010 chỉ được gán lawfirm nhờ fallback
   `team_id`. Lưu ý thêm: `tenant` không nằm trong 3 tag bắt buộc, nên `untagged_share` (5.8%) đánh giá thấp mức thiếu tag theo tenant (8.3%).
2. Luật gateway đề xuất:
   - **Gán tag từ phía server, không tin client**: `user_id` và `tenant` lấy từ virtual API key/JWT đã xác thực (key gắn sẵn team/tenant), không lấy từ request body.
   - Request ở **env:prod** thiếu `feature` thì **từ chối (HTTP 400)** với thông báo rõ ràng. Riêng service account hệ thống được dùng `feature` mặc định khai báo sẵn trong cấu hình key.
   - Bật luật theo 2 giai đoạn: 1–2 tuần **log-only/shadow mode** (đo xem sẽ chặn những gì, báo cho các team), sau đó mới enforce.
     Như vậy không chặn nhầm request hợp lệ, mà `untagged_share` vẫn về 0.
3. Bắt đầu bằng **showback**: dữ liệu tag còn thiếu 8.3%, chưa đủ tin cậy để xuất hoá đơn, và các team cần thời gian sửa tag. Showback giúp tạo nhận thức mà không gây tranh chấp.
   Rủi ro: showback **không có lực ràng buộc**. Tenant thấy số nhưng không có động lực giảm, chi phí tiếp tục tăng. Cách giảm rủi ro: đặt mốc chuyển sang chargeback
   khi untagged < 2%, kèm budget alert theo tenant.

## Bài 3 · Routing & cascade theo Pareto

Baseline 100% Sonnet: resolution 98.3%, **$0.00819/resolved**. Quét ngưỡng (human_cost = 0):

| th | escalate | resolution | $/resolved | gate 90% |
|---:|---:|---:|---:|:---:|
| 0.0–0.3 | 0.0% | 81.8% | $0.00049 | FAIL |
| 0.5 | 10.7% | 87.4% | $0.00145 | FAIL |
| **0.6** | **17.4%** | **90.5%** | **$0.00199** | **PASS** |
| 0.7 | 24.0% | 93.8% | $0.00249 | PASS |
| 0.9 | 70.7% | 98.0% | $0.00620 | PASS |
| 1.0 | 100% | 98.3% | $0.00860 | PASS |

1. Với gate 90%, ngưỡng được chọn là **0.6** (resolution 90.5%, $0.00199/resolved). So với gọi thẳng Sonnet: 1 − 0.00199/0.00819 ≈ **tiết kiệm 75.6%** cost per resolved ticket.
   Đổi lại, resolution giảm 7.8 điểm (98.3% → 90.5%). Ngưỡng này nằm ngay sát gate nên biên an toàn rất mỏng (xem câu 4).
2. Với `human_cost_usd = 1.5`, ngưỡng tối ưu **nhảy lên 1.0**: $0.0345/resolved, và đường Pareto chỉ còn đúng điểm 1.0.
   Lý do: mỗi ticket không giải quyết được tốn $1.50, gấp khoảng 500 lần một call Sonnet (~$0.003). Lúc này resolution rate quyết định cost, nên ngưỡng thấp trở nên rất đắt
   (th 0.6: $0.159/resolved, gấp 4.6× baseline). Thực tế ở mức này **cascade còn thua gọi thẳng Sonnet** ($0.03454 so với $0.03413), vì th = 1.0 trả thêm call Haiku mà không cải thiện resolution.
   Kết luận: khi escalation sang người đắt, nên tối ưu resolution trước rồi mới tối ưu model cost.
3. Cascade đắt hơn gọi thẳng Sonnet ở **th = 1.0** ($0.00860 so với $0.00819; quét mịn cho thấy từ th ≥ 0.98).
   Ở đó gần như mọi ticket bị escalate, mà ticket bị escalate **trả cả hai lần call** (Haiku + Sonnet). Tiền Haiku thành chi phí "thừa" (~5% mỗi call Sonnet),
   trong khi câu trả lời cuối vẫn là của Sonnet nên resolution không tăng. Cascade chỉ có lời khi phần lớn ticket dừng ở Haiku.
4. Trước khi đưa vào production cần kiểm thêm:
   - **Calibration của confidence trên dữ liệu thật**: phân phối confidence giả lập (dễ 0.75–0.99, khó 0.30–0.80) có thể khác hẳn thực tế.
   - **Biên an toàn và độ ổn định**: 90.5% chỉ hơn gate 0.5 điểm. Cần khoảng tin cậy (bootstrap) trên tập eval thật và lớn hơn, đủ đại diện theo intent, ngôn ngữ, tenant. Nên cân nhắc 0.7 làm ngưỡng an toàn.
   - **Chất lượng theo segment**: resolution trung bình qua gate nhưng có thể trượt ở nhóm ticket quan trọng (hoàn tiền, pháp lý).
   - **Latency và TTFT**: ticket bị escalate chịu hai lần latency (xem bài 7: p95 latency 3,900 ms, sát SLO 4,000 ms).
   - Chi phí human escalation thật (câu 2 cho thấy nó làm đổi hẳn ngưỡng tối ưu), sau đó **shadow/canary** rồi mới rollout, kèm theo dõi drift.

Biểu đồ: `pareto.png` (vẽ bằng `ex03_cascade_pareto/plot_pareto.py`).

## Bài 4 · Prompt caching

Sonnet, prefix 8,000 + suffix 200 + output 500: không cache **$0.02140/req → $64,200/tháng**; cache hit 80% **$0.01004/req → $30,120/tháng** (giảm 53%). Khớp slide.

1. Hit rate hoà vốn (Sonnet): **TTL 5m = 20.8%** (= 0.25/1.20), **TTL 1h = 51.3%** (= 1/1.95). Với Haiku: 21.7% và 52.6%.
   Nên trả thêm cho TTL 1h khi khoảng cách giữa các request dùng chung prefix **thường lớn hơn 5 phút** (traffic thưa, ban đêm, tenant nhỏ, agent chạy job chờ tool lâu).
   Lúc đó cache 5m hết hạn liên tục, hit rate thực tế thấp và có thể dưới 20.8%. Điều kiện là hit rate đạt được với 1h phải vượt khá xa 51.3%.
   Nếu traffic dày (nhiều request/phút) thì TTL 5m tự được làm mới, không cần 1h.
2. Cache là **prefix cache**: khoá cache là toàn bộ token từ đầu prompt tới breakpoint. Đặt order ID (khác nhau mỗi khách) lên đầu thì prefix của mọi request khác nhau ngay từ token đầu tiên.
   `shared_prefix_tokens` = 0. Mô phỏng: chỉ **2 hit / 8 miss** (hai hit đó chỉ do A1, B2 lặp lại), so với **9 hit / 1 miss** khi đặt prefix ổn định trước.
   Mỗi miss vẫn **ghi** prefix vào cache với hệ số 1.25× giá input, nên trả write premium mà gần như không bao giờ đọc lại.
   Ở hit 20% cost là $0.02156, **đắt hơn** không cache ($0.02140), đúng như ứng viên "order ID lên đầu" ở bài 7 (+11% cost).
3. Sau khi cache (hit 80%), output 500 token × $10/MTok = $0.005, tức **≈ 49.8%** cost của request ($0.01004). Prefix còn $0.00464, suffix $0.0004.
   Đòn bẩy tiếp theo là **output**: giới hạn `max_tokens`, yêu cầu câu trả lời ngắn và có cấu trúc, cắt reasoning thừa, chuyển request đơn giản sang model rẻ hơn (cascade bài 3),
   và dùng **Batch API (−50%)** cho các tác vụ không cần realtime.
4. (Tuỳ chọn) Chưa chạy llama.cpp. Dự đoán: layout "order ID lên đầu" làm KV-cache prefix không tái sử dụng được nên mỗi request phải prefill toàn bộ ~8k token, TTFT tăng rõ.
   Layout prefix ổn định chỉ cần prefill phần suffix ~200 token.

## Bài 5 · Semantic-cache trap

| Ngưỡng | Hits | False hits | False-hit rate | Với entity guard |
|---:|---:|---:|---:|---|
| 0.80 | 11 | 8 | 73% | 3 hits, 0 false |
| 0.85 | 8 | 7 | **88%** | 1 hit, 0 false |
| 0.90 | 7 | 6 | 86% | 1 hit, 0 false |
| 0.95 | 0 | 0 | 0% | 0 hits |

1. Ở ngưỡng 0.85, false-hit rate là **7/8 = 87.5%**: cứ 8 câu trả lời lấy từ cache thì 7 câu là đáp án của **một đơn hàng/số điện thoại/mã giảm giá khác**.
   Hậu quả với khách: nhận sai trạng thái giao hàng hoặc hoàn tiền, được báo mã SALE20 dùng được trong khi thật ra là SALE50, hoặc thấy đơn của người khác qua tra cứu theo số điện thoại.
   Đây là **lộ dữ liệu cá nhân** (vi phạm quyền riêng tư), gây mất niềm tin và phát sinh ticket khiếu nại, tức tốn thêm chi phí thay vì tiết kiệm.
2. Ở 0.95 false hit về 0 nhưng **hit rate cũng về 0** (0/16), vì cache không còn trả lời được gì nên không tiết kiệm được đồng nào.
   Sâu xa hơn, near-miss có similarity **cao hơn** paraphrase (cặp SALE50/SALE20 đạt 0.930, cao nhất bảng; nhiều paraphrase thật chỉ 0.5–0.8).
   Hai phân phối chồng lên nhau, nên **không có ngưỡng nào** tách được chúng. Similarity đo "giống chữ/ý", không đo "cùng đáp án".
3. Entity guard chỉ bắt được khác biệt **có chữ số**. Nó bỏ sót:
   - phủ định và cực tính: "có hỗ trợ trả góp" vs "**không** hỗ trợ trả góp", "đã nhận" vs "chưa nhận";
   - ngày và số viết bằng chữ: "mùng năm" vs "mùng sáu", "hôm qua" vs "hôm nay", "tháng sau";
   - tên riêng hoặc thực thể không có số: tên sản phẩm (iPhone Pro vs Pro Max), thành phố ("giao Hà Nội" vs "giao Đà Nẵng"), tên người, email;
   - ngữ cảnh người dùng: cùng câu "đơn của tôi đâu?" nhưng **user khác nhau**.

   Cần thêm: cache key theo user/tenant, chỉ cache các câu hỏi chung (FAQ) không chứa dữ liệu cá nhân, NER cho ngày/địa danh/sản phẩm, và bộ kiểm tra cực tính.
4. Chưa đo (không có API key Gemini). Lập luận: embedding thật đẩy paraphrase lên cao (dễ hit hơn), nhưng cũng coi near-miss gần như giống hệt,
   vì embedding vốn ít nhạy với chữ số (#48213 vs #48291 gần như cùng vector). Do đó bẫy **nặng thêm**: điểm cao tạo cảm giác an toàn, dễ khiến đội chọn ngưỡng thấp để tăng hit rate,
   trong khi near-miss vẫn lọt. Entity guard hoặc cache key theo entity vẫn bắt buộc.

## Bài 6 · Log sampling

Tổng 50,000 log → giữ **8,538** (giảm **5.9×**); ERROR giữ **98/98**. 1M log/ngày × 4 KB: **$2.10/ngày → $0.36/ngày**.

1. Mức giảm đo được là **5.9×**, thấp hơn mức 10–100× trên slide. Lý do: **11.3% trace (567/5,000) thuộc diện phải giữ 100%**
   (369 trace có WARN/ERROR, 176 trace chậm >10s, 45 trace cost >$1; có trùng nhau). Riêng nhóm này đã chiếm 5,670 log, tức 2/3 số log giữ lại.
   Phần trace bình thường chỉ góp 2,868 log. Tập giả lập có tỉ lệ lỗi/chậm cao (5% WARN, 2% ERROR, 3% chậm), trong khi hệ thống production khoẻ thường < 1%.
   Thêm nữa mỗi trace có 6 INFO giữ ở 10%. Tỉ lệ trace bất thường càng thấp và DEBUG càng nhiều thì mức giảm càng tiến tới 10–100×.
2. Dùng chung `bucket(trace_id)` giúp **giữ hoặc bỏ cả trace một cách nhất quán** (consistent sampling). Trace được giữ thì đủ mọi log INFO (và DEBUG nếu bucket < 1%),
   nên đọc lại được toàn bộ luồng agent loop. Nếu tung đồng xu riêng cho từng log, mỗi trace chỉ còn vài log rời rạc ngẫu nhiên và không trace nào đọc được trọn vẹn.
   Ngoài ra bucket **tất định**: các service khác nhau (gateway, agent, tool) tự quyết định giống nhau mà không cần phối hợp, và chạy lại cho cùng kết quả.
3. Head sampling quyết định **ngay khi trace bắt đầu**, lúc chưa biết trace sẽ chậm hay đắt (latency và cost chỉ biết khi trace kết thúc).
   Với head sampling 10%, khoảng **90% trace chậm >10s và trace cost >$1 bị bỏ**, mà đó lại là các outlier cần nhất cho debug và FinOps (runaway loop, prompt phình to).
   Trace có ERROR xảy ra ở bước sau cũng bị mất. Tail sampling buffer trace tới khi xong rồi mới quyết định.
4. Cách chỉnh mà vẫn giữ ngân sách:
   - giữ một tỉ lệ nhỏ trace bình thường **trọn vẹn** (ví dụ 1–2% theo bucket, đủ mọi level) làm mẫu "baseline";
   - sampling **phân tầng** theo feature/tenant/model để nhóm nhỏ vẫn có mẫu;
   - chuyển log trace bình thường sang **metrics/aggregate** (đếm step, token, latency histogram) thay vì log thô;
   - log chi tiết chỉ lưu ở **tier rẻ** (ingest nhưng không index, hoặc archive S3 với retention ngắn) và chỉ rehydrate khi cần;
   - bật **sampling động** (tăng tỉ lệ tạm thời cho một feature khi debug) kèm budget cap cho cost log.

## Bài 7 · Cut-validation gate

SLO: eval ≥ 0.90, sụt eval ≤ 0.02, p95 latency ≤ 4,000 ms, p95 TTFT ≤ 800 ms, cost phải giảm. Baseline: eval 0.920, $0.00819/resolved.

| Ứng viên | eval | p95 latency | p95 TTFT | Cost | Kết quả |
|---|---:|---:|---:|---:|---|
| Cascade th 0.6 | 0.905 | 3,900 ms | 700 ms | −76% | **PASS** (exit 0) |
| 100% Haiku | 0.818 | 1,900 ms | 300 ms | −94% | FAIL: `eval_below_min`, `eval_regression` |
| Scale-to-zero ban đêm | 0.920 | 9,400 ms | 8,900 ms | −17% | FAIL: `latency_p95`, `ttft_p95` |
| Cache, order ID lên đầu | 0.920 | 3,350 ms | 560 ms | +11% | FAIL: `no_savings` |

1. Rẻ nhất là **100% Haiku** ($0.00049/resolved, −94%). Nó bị loại vì chất lượng: eval 0.818 < 0.90 tối thiểu, và sụt 0.102 so với baseline (cho phép tối đa 0.02).
   Như bài 1 và bài 3 đã chỉ ra, chất lượng thấp đẩy chi phí sang escalation sang người, nên số "−94%" là ảo nếu tính cost per resolved ticket đầy đủ.
2. Fail là do **cold start**: 2/20 mẫu có TTFT 8.9–9.3 s. Cách giữ phần lớn khoản tiết kiệm:
   - **scale-to-one thay vì scale-to-zero** (giữ 1 replica warm nhỏ, hoặc GPU nhỏ hơn ban đêm);
   - **pre-warm theo lịch hoặc dự báo** (bật lại trước giờ có traffic) và giảm thời gian khởi động (cache model weights trên local disk, snapshot);
   - **fallback sang API** (Haiku/Sonnet) cho request đến khi đang cold start, trong lúc instance khởi động nền. Traffic đêm ít nên chi phí fallback nhỏ, và p95 TTFT về mức của API.
3. Mục đích của một lần "cắt cost" là giảm cost per resolved ticket. Ứng viên order ID lên đầu **tăng cost 11%** (trả write premium mà gần như không hit, xem bài 4)
   trong khi không cải thiện chất lượng hay latency. Ship nó chỉ thêm rủi ro và độ phức tạp mà không có lợi ích. Gate đánh fail để buộc sửa layout prompt (prefix ổn định trước) rồi đo lại.
   Không có luật này, một thay đổi "nhân danh tiết kiệm" có thể lặng lẽ làm tăng chi phí.
4. Gắn script vào **CI như một required check** trên mọi PR thay đổi cấu hình router (ngưỡng cascade, model mapping), prompt template, cấu hình cache, autoscaling.
   Gate chạy trên eval set và số đo latency từ shadow/canary, và chạy lại ở bước **canary trước khi rollout 100%** (đầu vào là số liệu production thật).
   Exit code 1 thì chặn merge/deploy. Quyền override: chỉ **owner của service (tech lead) cùng owner FinOps/product** phê duyệt **hai người**,
   có lý do bằng văn bản, thời hạn và ghi audit log. Không cho tác giả PR tự override.
   Riêng `eval_below_min` (chất lượng dưới mức tối thiểu) không được override.
