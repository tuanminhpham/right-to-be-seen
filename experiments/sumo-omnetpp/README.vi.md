# The Right to Be Seen | Thử nghiệm S1 với SUMO, OMNeT++ và Veins

[English](README.md) · [Báo cáo thiết kế PDF](../../docs/RTBS-SUMO-OMNeT-Design-VI.pdf) · [Kết quả](results/)

Bản nghiên cứu thăm dò ngày 19/12/2026 có sử dụng AI hỗ trợ lập trình và soạn tài liệu. Dùng quỹ đạo SUMO và mạng IEEE 802.11p trong Veins để đo lúc xe có thông tin về một người đi bộ. Chưa mô phỏng camera thật, nhận dạng, phanh hoặc tương tác nhường đường. Chưa hiệu chuẩn cho một địa điểm thực tế. Toàn bộ quỹ đạo và bản tin đều tổng hợp.

## Xem kết quả nhanh

Mở [summary.csv](results/summary.csv) và [freshness-summary.csv](results/freshness-summary.csv). Lọc `goal_ms=1500` ở bảng thứ nhất, `variant=main` ở bảng thứ hai. Mỗi hàng ứng với 30 cảnh. So sánh thêm [phase-summary.csv](results/phase-summary.csv) khi dịch thời điểm chặn đầu ra trạm. Trong các cột đếm số ca trễ hoặc thiếu tin mới, giá trị nhỏ hơn là tốt hơn.

- Chạy 30 quỹ đạo, seed 101–130. Mỗi quỹ đạo có 6 điều kiện × 2 quy tắc chọn × 2 trạng thái tín hiệu, tổng cộng 720 lượt chính. Chạy thêm 6 thời điểm chặn × 2 quy tắc × 2 trạng thái trên cùng 30 quỹ đạo, thêm 720 lượt. Mốc gốc dùng lại log chính.
- Khi xử lý biên bận, OFF không trễ ở lần đầu. Ở mốc đánh giá, 14/30 cảnh dùng cycle và 21/30 cảnh dùng oldest thiếu thông tin mới. Chỉ số này được bổ sung sau khi xem kết quả đầu tiên.
- Với mốc 1.500 ms, chỉ cần dịch thời điểm bắt đầu chặn từ −2.300 sang −2.200 ms, số ca trễ OFF của cycle và oldest đổi từ 8 và 13 thành 10 và 5. Đây là tương tác giữa lịch phục vụ và thời điểm gián đoạn.
- Các mốc báo trước và tuổi tối đa 500 ms là lựa chọn để khảo sát. Chưa có căn cứ dùng làm chuẩn an toàn hay kết luận chính sách nào tốt hơn ngoài thực địa.

## 1. Lấy mã nguồn và kiểm tra lại từ nhật ký

Để chạy mô phỏng từ đầu, chuyển thẳng đến mục 2. Cách kiểm tra nhanh ở mục này chỉ cần Git và Python có thư viện chuẩn `lzma`. Trên Windows có thể dùng `py -3` thay cho `python3`.

```sh
git clone https://github.com/tuanminhpham/right-to-be-seen.git
cd right-to-be-seen/experiments/sumo-omnetpp
python3 -B tools/reproduce.py
```

Chương trình giải nén nhật ký trong thư mục tạm, đối chiếu mã băm của 30 quỹ đạo, kiểm tra điều kiện đối chứng, tính lại 9 bảng và so khớp từng byte. Dòng cuối cần hiện `PASS 9/9 tables match byte for byte.`

Dùng `bash scripts/run.sh verify` để chạy thêm 6 bài kiểm thử chỉ số. Trên Linux, `sha256sum -c SHA256SUMS` kiểm tra tính toàn vẹn của các tệp trong thư mục thử nghiệm. Hai lệnh này có thể chạy ngoại tuyến sau khi tải mã nguồn.

## 2. Cài đặt từ đầu trên Ubuntu 22.04 hoặc WSL2 Ubuntu 24.04

Có thể bắt đầu ngay tại mục này, bỏ qua mục 1. Bộ mô phỏng dùng Linux x86-64, Bash, SUMO 1.22.0, OMNeT++ 6.1.0 core và Veins 5.3.1. Máy cần Internet trong lúc cài đặt. Các bảng tham chiếu ban đầu được tạo trên Debian 13 với GCC 14.2 và Python 3.12.16.

**Kiểm chứng ngày 19/12/2026.** Trên mỗi nền tảng, 1.440 lượt mô phỏng đã hoàn thành và 9/9 bảng CSV khớp từng byte. Xem [biên bản kiểm thử và mã SHA-256](../../docs/s1-verification.md).

| Nhật ký GitHub Actions | Máy chạy | GCC | Python |
| --- | --- | --- | --- |
| [Ubuntu 22.04.5 LTS](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179/job/155723531050) | Linux x86-64 | 11.4.0 | 3.10.12 |
| [Ubuntu 24.04 LTS trên WSL2](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179/job/155723530789) | Windows Server 2025 | 13.3.0 | 3.12.3 |

### 2.1. Mở Ubuntu

Nếu đang dùng **Ubuntu 22.04**, chuyển đến mục 2.2. Trên **Windows dùng WSL2**, mở PowerShell và kiểm tra danh sách bản phân phối.

```powershell
wsl.exe --list --verbose
```

- Nếu chưa có Ubuntu 24.04, mở PowerShell với quyền quản trị, chạy `wsl.exe --install -d Ubuntu-24.04`, khởi động lại nếu máy yêu cầu và tạo tài khoản Linux khi mở lần đầu.
- Chạy lại lệnh liệt kê. Cột `VERSION` phải ghi `2`. Nếu là `1`, [sao lưu bản phân phối trước khi chuyển](https://learn.microsoft.com/en-us/windows/wsl/basic-commands#set-wsl-version-to-1-or-2) rồi chạy `wsl.exe --set-version Ubuntu-24.04 2`.
- Dùng đúng tên hiện trong cột `NAME` nếu tên khác `Ubuntu-24.04`. Mở Ubuntu bằng lệnh sau.

```powershell
wsl.exe -d Ubuntu-24.04
```

Từ đây, chạy tất cả các lệnh trong **Bash của Ubuntu**. Dùng `cat /etc/os-release` để xem phiên bản Ubuntu và `uname -r` để xem nhân Linux. Ở cấu hình WSL2 đã thử nghiệm, Ubuntu có phiên bản 24.04 và tên nhân có chuỗi `microsoft-standard-WSL2`. Đặt mã trong thư mục nhà Linux, tránh `/mnt/c` và đường dẫn có khoảng trắng.

### 2.2. Cài các gói hệ điều hành

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
    build-essential pkg-config bison flex m4 perl curl ca-certificates git \
    python3 python3-venv libgl1 libx11-6 libxext6 libxrender1 zlib1g
```

Chỉ bước cài gói hệ điều hành cần `sudo`. Mở một phiên Bash chưa nạp môi trường OMNeT++ khác trước khi chạy mục 3.

## 3. Tái lập toàn bộ bằng một lệnh sau khi lấy mã

Lệnh `mktemp` tạo thư mục mới trong thư mục nhà và giữ nguyên các lần chạy trước. Mỗi lần muốn kiểm thử cài đặt từ đầu, chạy lại cả khối này.

```bash
cd ~
src=$(mktemp -d "$HOME/rtbs.XXXXXXXX")
git clone https://github.com/tuanminhpham/right-to-be-seen.git "$src" && cd "$src"
git rev-parse HEAD
bash experiments/sumo-omnetpp/scripts/reproduce-all.sh
```

Để chạy đúng phiên bản đã kiểm chứng, chèn lệnh `git switch --detach 80ed53d7e7b6b3b3833adb9ba4907e3a9e7fc2d1` ngay sau dòng `git clone ... && cd "$src"`.

[Kịch bản chạy toàn bộ](scripts/reproduce-all.sh) dùng thư mục `experiments/sumo-omnetpp/.local/` của bản mã vừa tải và bỏ qua hai biến `RTBS_PREFIX`, `RTBS_USE_SYSTEM`. [Trình cài đặt](scripts/install.sh) kiểm tra SHA-256 của mã nguồn OMNeT++ và Veins, cài `eclipse-sumo==1.22.0` trong môi trường Python riêng rồi biên dịch các thư viện và ứng dụng S1. Chế độ Cmdenv không cần giao diện đồ họa, INET, Simu5G hay máy chủ TraCI. Xem điều khoản sử dụng của [OMNeT++](https://github.com/omnetpp/omnetpp/releases/tag/omnetpp-6.1.0), [Veins](https://veins.car2x.org/download/) và [SUMO](https://eclipse.dev/sumo/).

| Bước | Dấu hiệu hoàn thành |
| --- | --- |
| Demo gốc | 12 kiểm thử đạt. 4 bảng CSV và `index.html` được tạo lại trong thư mục tạm và khớp từng byte với bản gốc. |
| `verify` | 6 kiểm thử chỉ số đạt. Cả 9 bảng tính từ nhật ký có sẵn đều khớp. |
| `smoke` | 3 kiểm thử hình học đạt. Seed 101 chạy 24 lượt và khớp 12 cặp OFF/ON. |
| `demo` | Khớp 180/180 cặp của demo, mỗi cặp đối chiếu 16 trường số với độ trễ cố định. |
| `full` | Tạo lại 30 quỹ đạo SUMO, seed 101–130. Chạy 720 lượt chính và 720 lượt bổ sung. Cả 9 bảng tính từ mô phỏng mới đều khớp từng byte. |

Cần thấy **hai lần** thông báo `PASS 9/9 tables match byte for byte.` Lần đầu xác nhận kết quả tính từ nhật ký lưu sẵn. Lần thứ hai phải xuất hiện sau dòng `Fresh S1 simulations and comparison`, tiếp theo là `Results: .../runs/full.XXXXXXXX`. Giữ thư mục này, gồm `versions.txt`, các bảng CSV và nhật ký mô phỏng. Các bảng tham chiếu trong `results/` được giữ nguyên.

### Chạy riêng từng bước

Muốn kiểm tra lỗi từng bước, từ thư mục gốc của kho mã chạy các lệnh sau cho S1. Sau lần cài đặt đầu, chỉ cần chạy `bash scripts/run.sh full` tại `experiments/sumo-omnetpp` để tạo một bộ kết quả mới.

```bash
cd experiments/sumo-omnetpp
sha256sum -c SHA256SUMS
bash scripts/run.sh verify
bash scripts/install.sh
bash scripts/run.sh smoke
bash scripts/run.sh demo
bash scripts/run.sh full
```

Để kiểm tra bằng tay, mở `pairs.csv` và tìm seed 101, chính sách `cycle` và trường hợp `link_loss`. Thời gian báo trước OFF xấp xỉ 1.399,55 ms. Trong trường hợp `both`, mẫu từ trạm đã quá cũ nên nguồn đầu tiên được chấp nhận là quan sát trên xe, báo trước 250 ms.

### Kiểm tra đủ 1.440 lượt và 9 bảng kết quả

Từ `experiments/sumo-omnetpp`, thay `runs/full.XXXXXXXX` bằng đường dẫn thư mục của lần chạy vừa xong. Lệnh Python phải báo khớp 9/9 bảng. Lệnh `grep` kết hợp `wc -l` phải in **60** và không báo thiếu tệp. Mỗi seed có hai nhật ký, mỗi nhật ký ghi 24 lượt thành công, tổng cộng 30 × 2 × 24 = 1.440 lượt.

```bash
run_dir=runs/full.XXXXXXXX
python3 -B tools/reproduce.py --compare "$run_dir"
grep -hFx 'Run statistics: total 24, successful 24' "$run_dir"/{101..130}/{simulation,extra}.log | wc -l
cat "$run_dir/versions.txt"
```

Muốn kiểm thử trên hai máy mới của GitHub, mở [GitHub Actions](https://github.com/tuanminhpham/right-to-be-seen/actions/workflows/rtbs-platforms.yml), chọn **Run workflow**, chọn nhánh `main` và bấm chạy. [Quy trình](../../.github/workflows/rtbs-platforms.yml) kiểm tra hệ điều hành và commit trước khi chạy. Máy Windows nhập một bản Ubuntu mới vào WSL2 và chạy bằng tài khoản Linux thông thường. Cuối mỗi nhật ký có phiên bản phần mềm và mã SHA-256 của 9 bảng.

### Tùy chọn và xử lý lỗi

- Nếu gặp `tar: Cannot change ownership` trong môi trường Linux có ánh xạ UID hạn chế, dùng bản cài đặt đã cập nhật. Tùy chọn `--no-same-owner` giữ quyền sở hữu tệp cho tài khoản đang cài.
- Các lệnh dưới đây dùng khi chạy riêng từng bước tại `experiments/sumo-omnetpp`.
- Máy ít bộ nhớ có thể dùng `JOBS=2 bash scripts/install.sh` và `WORKERS=1 bash scripts/run.sh full`. Mặc định chương trình biên dịch với 4 tác vụ và chạy 3 quỹ đạo chính song song.
- Để đặt thư viện ở vị trí khác, chạy `export RTBS_PREFIX="$HOME/rtbs-stack"` trước khi cài và trong mỗi cửa sổ Bash mới. Nếu đã có đủ bộ mô phỏng, nạp `setenv` của OMNeT++, khai báo `VEINS_HOME` trỏ tới thư mục Veins đã biên dịch, kiểm tra `sumo --version` và chạy `RTBS_USE_SYSTEM=1 bash scripts/run.sh smoke`.
- Khi biên dịch có thể xuất hiện cảnh báo thiếu mô đun Python tùy chọn của IDE. Kiểm tra thông báo cuối `Built the S1 experiment.` Nếu lỗi `libGL.so.1`, kiểm tra lại gói `libgl1` và các thư viện đồ họa trong lệnh cài đặt.
- Nếu thấy `DIFF`, xem tên bảng và dòng sai khác, sau đó kiểm tra `versions.txt`, `<seed>/scene.json`, `simulation.log` và `extra.log`. Khác biệt trình biên dịch hoặc nền tảng có thể ảnh hưởng số thực. Giữ nguyên các bảng tham chiếu để đối chiếu.

### Chấm lại một lần chạy đã có đủ nhật ký

Đổi `runs/full.X` thành đường dẫn in ra từ lệnh `full`. Các lệnh này tính lại bảng trong thư mục đã chọn, không chạy lại bộ mô phỏng.

```sh
run_dir=runs/full.X
python3 -B tools/analyze.py "$run_dir"
python3 -B tools/phase.py "$run_dir" --reuse
python3 -B tools/paired.py "$run_dir"
python3 -B tools/freshness.py "$run_dir"
python3 -B tools/reproduce.py --compare "$run_dir"
```

`analyze.py` kiểm tra thêm hai ngưỡng tuổi 250 và 1.000 ms, đối chứng bỏ vật cản và tầm quan sát trên xe 75 m. Những biến thể này dùng lại nhật ký mạng vì chỉ thay đổi cách nhận thông tin trên xe và xe không gửi phản hồi. Nếu thay đổi nguồn phát, quỹ đạo, bộ lập lịch hoặc trạm, cần tạo lại sự kiện mạng.

## 4. Đối chiếu với demo gốc

Bước này có sẵn trong `reproduce-all.sh`. Để chạy riêng sau khi cài đặt, tại `experiments/sumo-omnetpp` dùng lệnh sau.

```sh
bash scripts/run.sh demo
```

Đã khớp 180/180 cặp và 16 trường số trên mỗi cặp của [demo tại commit 10293d8](https://github.com/tuanminhpham/right-to-be-seen/tree/10293d8165fc690ba1ee37005994f5c539fe123a). Dữ liệu đối chiếu có sẵn trong [demo/data/edge.csv](../../demo/data/edge.csv).

Bài kiểm tra dựng lại thời điểm quan sát A/B/C và 6 hoán vị. Nó dùng sự kiện chọn, hoàn tất và chặn trước MAC của mã C++, rồi áp độ trễ cố định như demo để so sánh. Các thời điểm nhận thực tế của Veins không dùng trong kiểm tra này. Kết quả S1 dùng thời điểm nhận thực tế. Không gộp hai bộ kết quả.

## Mô hình và dữ liệu

- `sumo/` gồm mạng đường, mẫu tuyến, bộ sinh cảnh, quy tắc quan sát và ví dụ seed 101. Xem [mô tả tọa độ](sumo/README.md). Quỹ đạo FCD 50 ms, kiểm tra cảm biến 100 ms trong 5 giây trước T. T là lúc người đi bộ vào làn. Lúc đó xe vẫn còn cách vị trí giao cắt.
- `omnet/` gồm Street.ned, Experiment.cc, omnetpp.ini, radio.xml và build.sh. Lớp TraceMotion giữ nguyên vị trí giữa hai mẫu. Hệ tọa độ tịnh tiến thêm 100 m trên cả hai trục. Các nút 0, 1, 2 là xe nhận, trạm và thiết bị phát cá nhân. Nút 3–10 là nguồn nền chỉ phát ở congested. Module Car được tái sử dụng làm vỏ chứa radio của cả ba loại nút. Đối tượng không trang bị radio vẫn có thể được trạm quan sát.
- Bản tin dùng BaseFrame1609_4, mã loại và chỉ số cục bộ trong PSID, thời điểm lấy mẫu trong timestamp. Đây là mô hình thời gian đơn giản, chưa mã hóa CPM/VAM. Không có sai số liên kết đối tượng. Lịch chọn không đọc trạng thái tín hiệu, lịch mất gói hoặc mốc tương lai. Mọi ID trong nhật ký thô chỉ phục vụ kiểm tra mô phỏng.
- Seed quỹ đạo là i. Thứ tự chọn ban đầu lấy từ 70000+i, pha nguồn nền từ 80000+i, seed-set của OMNeT++ là 90000+i. Mỗi nút có luồng ngẫu nhiên riêng. Đây là thiết kế ghép cặp, không bảo đảm mọi lần rút số ngẫu nhiên của MAC giống nhau sau khi một nút thay đổi phát sóng.
- Mỗi chu kỳ 100 ms chọn tối đa một mẫu, xử lý FIFO trong 100 ms cho mỗi lượt khả dụng. Thời gian chờ bằng thời gian chuyển xuống MAC trừ thời gian lấy mẫu trừ 100 ms. Lượt bận giữ mẫu trong FIFO. Sự cố link_loss chặn đầu ra trạm theo mốc hoàn tất trước MAC, khác với mất gói phát sinh trên kênh.
- Cấu hình mặc định cố ý tạo cảnh có che khuất và ba đối tượng tranh lượt. Nếu một seed không thỏa cấu hình, trình sinh báo lỗi. Không tự loại hay thay thế seed. Tập thăm dò này không đại diện cho lưu lượng giao thông Việt Nam.

## Từ điển kết quả

| Tệp trong results | Cách đọc |
| --- | --- |
| pairs.csv | 360 hàng, mỗi hàng ghép OFF với ON trên cùng seed, điều kiện và chính sách. off_ms, on_ms, masked_ms là thời gian báo trước. gap_ms = on_ms − off_ms. information_ms = on_ms − masked_ms. load_ms = masked_ms − off_ms. no_valid đánh dấu không có bản tin hợp lệ. |
| summary.csv | Số trễ cho 4 mốc. helped_n đếm OFF trễ nhưng ON đạt, hurt_n đếm chiều ngược lại. CBR là phần thời gian bận kênh trên cửa sổ 5 giây, từ 0 đến 1. |
| contrasts.csv | Từng seed và điều kiện. H1 lấy ON trừ OFF. H2 lấy chênh lệch khi can thiệp trừ cơ sở. H3 lấy tỷ lệ trễ cycle trừ oldest hoặc thời gian báo trước oldest trừ cycle. Dấu dương của H3 có lợi cho oldest. |
| sensitivity.csv | Bảng tổng hợp cho cấu hình mặc định và 4 phép thay đổi cách chấm. |
| phase.csv, phase-summary.csv | 7 mốc bắt đầu chặn đầu ra, giữ thời lượng 700 ms, chỉ thay đổi điều kiện link_loss. Mốc đầu thuộc cửa sổ, mốc cuối nằm ngoài. |
| freshness.csv, freshness-summary.csv | Ở D = T − 1500 ms, kiểm tra tồn tại mẫu thỏa D − 500 ms ≤ thời điểm lấy mẫu ≤ thời điểm nhận ≤ D. Giá trị no_fresh bằng 1 khi thiếu. |
| paired-bootstrap.csv | Lấy lại mẫu 10.000 lần theo cụm quỹ đạo, dùng seed 20261219. Mỗi quỹ đạo có trọng số bằng nhau. pp là điểm phần trăm. Các phân tích bổ sung có tính thăm dò. |
| event-logs.tar.xz | Một thư mục mỗi seed. Gồm quỹ đạo, tham số, lịch quan sát, vị trí radio, pha nguồn nền, cấu hình và ba log ứng dụng của từng lượt. Đường dẫn tuyệt đối trong các tệp INI lưu trữ được thay bằng đường dẫn tương đối. run.py tự sinh cấu hình mới khi chạy. |

Trong mỗi log, obj 0 là mục tiêu, 1 là xe đạp và 2 là người đi bộ phụ. sample_ms và event_ms tính theo T = 0. Dòng cbr cuối tệp là ngoại lệ, obj chỉ nút vô tuyến và event_ms chứa tỷ lệ bận kênh. road_submit tính cả gói chuyển cho MAC đúng T. Các gói đến từ T trở đi không được chấm là đến trước mốc. Mô phỏng chạy thêm 50 ms để thu log. Không suy ra mất gói vô tuyến bằng cách trừ mọi lần nhận khỏi số lần gửi mà chưa xử lý biên cửa sổ.

## Tài liệu tham khảo

- [Phương pháp của demo](https://github.com/tuanminhpham/right-to-be-seen/blob/10293d8165fc690ba1ee37005994f5c539fe123a/docs/methodology.md)
- [SUMO FCD output](https://sumo.dlr.de/docs/Simulation/Output/FCDOutput.html)
- [SUMO Pedestrians](https://sumo.dlr.de/docs/Simulation/Pedestrians.html)
- [Veins 5.3.1 và tính tương thích](https://veins.car2x.org/download/)
- [Các mô đun của Veins](https://veins.car2x.org/documentation/modules/)
