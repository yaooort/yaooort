"""Reviewed end-user tasks. All shell input is authored here, never taken from a feed or model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Demo:
    product: str
    task: str
    packages: str
    setup: str
    # Heading, literal command, expected stdout fragment.
    first: tuple[str, str, str]
    second: tuple[str, str, str]
    # Describe what the option changes and what it does not establish.
    notes: str
    ai: bool = False


SCAN = """convert -size 900x160 xc:white -font DejaVu-Sans -fill black -pointsize 62 -gravity center -annotate 0 'ORDER 2048' order.png"""
IMAGE = "convert -size 1200x800 gradient:skyblue-white photo.jpg"
LOG = r"printf 'info start\nerror disk full\ninfo done\n' > app.log"
TABLE = r"printf 'name,team,hours\nAda,design,3\nLin,sales,2\nMo,design,4\n' > hours.csv"
FILES = "mkdir -p receipts/archive\ntouch receipts/april.pdf receipts/archive/march.pdf receipts/notes.txt"
NOTES = r"printf '# Meeting\n\n- Book room\n- Send notes\n' > meeting.md"
DUPES = "mkdir -p photos/copy\nprintf 'original photo' > photos/a.jpg\ncp photos/a.jpg photos/copy/b.jpg\nprintf 'different' > photos/c.jpg"
IMAGE_TOOLS = "imagemagick fonts-dejavu-core"

DEMOS = {
    "tesseract-ocr/tesseract": Demo(
        "Tesseract",
        "从订单截图提取单号，省掉手抄数字",
        "tesseract-ocr tesseract-ocr-eng " + IMAGE_TOOLS,
        SCAN,
        ("把整行文字读出来", "tesseract order.png stdout -l eng --psm 7", "ORDER 2048"),
        (
            "只保留单号里的数字",
            "tesseract order.png stdout -l eng --psm 7 -c tessedit_char_whitelist=0123456789",
            "2048",
        ),
        "样图由 convert 生成，之后可换成自己裁好的单行截图。psm 7 按单行识别。白名单只保留 0 到 9 这十个数字，图片里还有日期和金额时要先裁掉它们。",
        True,
    ),
    "ocrmypdf/OCRmyPDF": Demo(
        "OCRmyPDF",
        "把扫描件变成能搜索、能复制的 PDF",
        "ocrmypdf img2pdf tesseract-ocr-eng poppler-utils " + IMAGE_TOOLS,
        SCAN + "\nimg2pdf --imgsize 300dpi order.png -o scan.pdf",
        (
            "给扫描件加文字层，另存识别文本",
            "ocrmypdf -l eng --output-type pdf --sidecar order.txt scan.pdf searchable.pdf\ncat order.txt",
            "ORDER 2048",
        ),
        ("直接从新 PDF 里搜索单号", "pdftotext searchable.pdf - | grep -n 2048", "1:ORDER 2048"),
        "img2pdf 把订单样图做成扫描件。保留 scan.pdf 原件，文字层可以在 PDF 阅读器中搜索。第二次搜索显示的 1 是文本行号。核对单号仍需对照原图。",
        True,
    ),
    "jbarlow83/img2pdf": Demo(
        "img2pdf",
        "把一组票据照片按指定顺序合成 PDF",
        "img2pdf poppler-utils imagemagick",
        "convert -size 600x800 xc:lightblue front.jpg\nconvert -size 600x800 xc:white back.jpg",
        (
            "先合并正反面，核对页数",
            "img2pdf front.jpg back.jpg -o receipts.pdf\npdfinfo receipts.pdf | grep Pages",
            "2",
        ),
        (
            "按 A4 纸张重新排版",
            "img2pdf --pagesize A4 front.jpg back.jpg -o print.pdf\npdfinfo print.pdf | grep 'Page size'",
            "A4",
        ),
        "用两张纯色样图代替票据。文件参数决定页序，打印前检查纸张尺寸和方向。合并图片不会识别图片上的文字。",
    ),
    "jgm/pandoc": Demo(
        "Pandoc",
        "把 Markdown 会议记录交给用 Word 的同事",
        "pandoc",
        NOTES,
        (
            "导出 Word 再读回纯文本",
            "pandoc meeting.md -o meeting.docx\npandoc meeting.docx -t plain",
            "Book room",
        ),
        (
            "同一份记录导出网页并检查标题",
            "pandoc meeting.md -s --metadata title=Meeting -o meeting.html\ngrep '<title>' meeting.html",
            "Meeting",
        ),
        "Word 文件便于继续修改，网页可以直接打开。回读能核对标题和列表内容，页面排版需要在对应软件中打开查看。",
    ),
    "BurntSushi/ripgrep": Demo(
        "ripgrep",
        "从长日志找出报错和前后发生的事",
        "ripgrep",
        LOG,
        ("先定位报错行", "rg -n error app.log", "2:error disk full"),
        ("把前后一行一起看", "rg -n -C 1 error app.log", "3-info done"),
        "冒号标记匹配行，短横线标记相邻行。-C 1 在两边各取一行，日志片段只能看出记录顺序。",
    ),
    "sharkdp/fd": Demo(
        "fd",
        "批量找回散落在子目录的 PDF 发票",
        "fd-find",
        FILES,
        ("列出所有 PDF", "fdfind -e pdf . receipts | sort", "archive/march.pdf"),
        ("排除已经归档的文件", "fdfind -e pdf -E archive . receipts", "april.pdf"),
        "fd-find 安装后的命令名为 fdfind。-e 限定扩展名，-E 跳过归档目录，两条命令都只列出路径。",
    ),
    "sharkdp/bat": Demo(
        "bat",
        "只查看大日志里出错的几行",
        "bat",
        LOG,
        ("对照行号看完整样例", "batcat --style=numbers --color=never --paging=never app.log", "info done"),
        ("取出指定行供排查", "batcat -p --color=never --paging=never -r 2:2 app.log", "error disk full"),
        "bat 包提供 batcat 命令。行号范围包括两端，纯文本便于复制，发送片段前检查里面的个人信息。",
    ),
    "ImageMagick/ImageMagick": Demo(
        "ImageMagick",
        "把大图缩成文章配图，再裁一张正方形封面",
        "imagemagick",
        IMAGE,
        (
            "等比例缩小并核对宽高",
            "convert photo.jpg -resize 600x preview.jpg\nidentify -format '%wx%h' preview.jpg",
            "600x400",
        ),
        (
            "从中间取一张方形封面",
            "convert photo.jpg -resize '300x300^' -gravity center -extent 300x300 cover.jpg\nidentify -format '%wx%h' cover.jpg",
            "300x300",
        ),
        "测试图是渐变色。缩放保留全图，填满方形后居中裁掉两侧，主体在边缘时要打开封面复查。",
    ),
    "exiftool/exiftool": Demo(
        "ExifTool",
        "发照片前检查并清除作者信息",
        "libimage-exiftool-perl imagemagick",
        IMAGE + "\nexiftool -overwrite_original -Artist=Demo photo.jpg",
        ("查看照片的作者字段", "exiftool -s -Artist photo.jpg", "Demo"),
        (
            "生成清除作者信息的副本",
            "exiftool -Artist= -o share.jpg photo.jpg\nexiftool -f -s -Artist share.jpg",
            "-",
        ),
        "只用自制图片。-o 写副本，-f 让不存在的字段显示横线。只检查 Artist，其他元数据例如位置需要另行检查。",
    ),
    "qpdf/qpdf": Demo(
        "qpdf",
        "从多页扫描件里单独取出一张票据",
        "qpdf img2pdf imagemagick",
        "convert -size 600x800 xc:skyblue front.jpg\nconvert -size 600x800 xc:white back.jpg\nimg2pdf front.jpg back.jpg -o receipts.pdf",
        ("先核对扫描件有多少页", "qpdf --show-npages receipts.pdf", "2"),
        ("单独导出第二页", "qpdf receipts.pdf --pages . 2 -- second.pdf\nqpdf --show-npages second.pdf", "1"),
        "两张纯色图片模拟票据。页码从 1 开始，点号指代原文件。导出后打开单页文件核对是否选对。",
    ),
    "johnkerl/miller": Demo(
        "Miller",
        "从 CSV 工时表找出哪个小组最忙",
        "miller",
        TABLE,
        ("按小组合计工时", "mlr --csv stats1 -a sum -f hours -g team hours.csv", "design,7"),
        ("把个人工时从高到低排列", "mlr --csv sort -nr hours hours.csv", "Mo,design,4"),
        "按 team 分组合计后每组只保留一行。排序仍然是个人记录，nr 表示按数值倒序。",
    ),
    "wireservice/csvkit": Demo(
        "csvkit",
        "从工时表提取需要发给同事的两列",
        "csvkit",
        TABLE,
        ("查看列名和位置", "csvcut -n hours.csv", "team"),
        ("只导出姓名和工时", "csvcut -c name,hours hours.csv > share.csv\ncat share.csv", "Mo,4"),
        "可以按列名选择和调整顺序，share.csv 是新文件，发送前打开检查有没有带上其他列。",
    ),
    "adrianlopezroche/fdupes": Demo(
        "fdupes",
        "找出改过文件名的重复照片",
        "fdupes",
        DUPES,
        ("递归找重复文件", "fdupes -r photos", "b.jpg"),
        ("只看重复文件汇总", "fdupes -rm photos", "duplicate"),
        "测试文件只模拟相同内容。改名不影响内容比对，重新压缩的相似图片未必相同。这里只列出结果，不删除。",
    ),
    "jbruchon/jdupes": Demo(
        "jdupes",
        "清理备份前找出跨目录的相同文件",
        "jdupes",
        DUPES,
        ("找出目录里的重复内容", "jdupes -r photos", "a.jpg"),
        ("在同一组中隐藏第一个文件", "jdupes -r -f photos", ".jpg"),
        "样例使用内容相同的两个文本文件模拟照片。-f 只改变显示，不删除文件，也不能判断哪一份是原图。",
    ),
    "sharkdp/hexyl": Demo(
        "hexyl",
        "确认后缀改错的图片到底是什么格式",
        "hexyl imagemagick",
        "convert -size 32x32 xc:skyblue sample.jpg\nconvert -size 32x32 xc:skyblue icon.png\ncp icon.png mystery.jpg",
        ("查看已知 JPEG 的开头", "hexyl --color never -n 8 sample.jpg", "ff d8"),
        ("核对被改过后缀的图片", "hexyl --color never -n 8 mystery.jpg", "PNG"),
        "两次都只看前 8 个字节。第一份 JPEG 以 ff d8 开头，第二份仍有 PNG 标记。改后缀只改了文件名，文件头可以判断格式线索，不能据此证明整个文件完好。",
    ),
    "eza-community/eza": Demo(
        "eza",
        "给归档资料生成一份目录清单",
        "eza",
        FILES,
        ("查看完整目录树", "eza --tree --color=never receipts", "march.pdf"),
        (
            "忽略归档文件夹再导出",
            "eza --tree --color=never --ignore-glob=archive receipts > current.txt\ncat current.txt",
            "april.pdf",
        ),
        "目录树保留层次，忽略 archive 后导出当前清单。发送清单之前检查文件名。",
    ),
    "lsd-rs/lsd": Demo(
        "lsd",
        "给共享文件夹列一份不带图标的目录树",
        "lsd",
        FILES,
        ("展开全部文件名", "lsd --tree --color never --icon never receipts", "march.pdf"),
        ("只看最外层", "lsd --tree --depth 1 --color never --icon never receipts", "april.pdf"),
        "目录很多时用 depth 限制显示层数，关闭颜色和图标后能直接复制到邮件。",
    ),
    "chmln/sd": Demo(
        "sd",
        "批量替换会议通知里的旧地址",
        "sd",
        r"printf 'Monday: Room A\nFriday: Room A\n' > invite.txt",
        ("先看替换后的内容", "sd 'Room A' 'Room B' < invite.txt", "Monday: Room B"),
        (
            "另存一份再核对原件",
            "sd 'Room A' 'Room B' < invite.txt > updated.txt\ncat invite.txt updated.txt",
            "Friday: Room A",
        ),
        "预览不会写入文件，重定向另存修改结果。最后先打印旧通知，再打印新通知。",
    ),
    "FFmpeg/FFmpeg": Demo(
        "FFmpeg",
        "把视频里的声音单独导出给转写工具",
        "ffmpeg",
        "ffmpeg -v error -f lavfi -i color=blue:s=320x240:d=3 -f lavfi -i sine=frequency=440:duration=3 -shortest demo.mp4",
        (
            "核对视频含有哪些轨道",
            "ffprobe -v error -show_entries stream=codec_type -of csv=p=0 demo.mp4",
            "video",
        ),
        (
            "提取单声道音频并检查采样率",
            "ffmpeg -v error -i demo.mp4 -vn -ac 1 -ar 16000 speech.wav\nffprobe -v error -show_entries stream=codec_type,sample_rate,channels -of default=nw=1 speech.wav",
            "sample_rate=16000",
        ),
        "使用蓝色画面和测试音。-vn 去掉画面，-ac 1 使用单声道。这里只准备文件，转写工具是否需要这种格式请按它的输入要求选择。",
    ),
    "rclone/rclone": Demo(
        "rclone",
        "备份文件后查出漏掉的文件",
        "rclone",
        "mkdir inbox backup\nprintf 'receipt' > inbox/march.txt\ncp inbox/march.txt backup/\nprintf 'invoice' > inbox/april.txt",
        (
            "对照原目录和备份文件名",
            "rclone lsf inbox --files-only | sort\nrclone lsf backup --files-only | sort",
            "april.txt",
        ),
        ("补齐备份再核对", "rclone copy inbox backup\nrclone lsf backup --files-only | sort", "april.txt"),
        "两个本地文件夹分别模拟原目录和备份。前两份列表按顺序输出，copy 不会删除备份目录中多余的文件。核对文件名不能证明全部内容都相同。",
    ),
}
