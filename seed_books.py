import random
from models.db import SAMPLE_CATEGORIES, get_db_connection, init_db

BATCH_SIZE = 25

# 11 thể loại bổ sung (giữ nguyên 6 thể loại gốc trong models/db.py -> tổng 17 thể loại)
EXTRA_CATEGORIES = [
    ("Văn học Việt Nam", "Tiểu thuyết, truyện ngắn hiện thực và đương đại Việt Nam."),
    ("Văn học nước ngoài", "Kiệt tác văn học kinh điển và hiện đại từ nhiều quốc gia."),
    ("Trinh thám & Kinh dị", "Tiểu thuyết phá án, suy luận, bí ẩn và kinh dị."),
    ("Khoa học viễn tưởng & Giả tưởng", "Sci-fi, phản địa đàng và thế giới giả tưởng sử thi."),
    ("Tâm lý học", "Tâm lý nhận thức, hành vi, giao tiếp và xã hội học."),
    ("Triết học", "Tư tưởng cổ đại, hiện đại từ phương Đông đến phương Tây."),
    ("Tài chính & Đầu tư", "Tài chính cá nhân, chứng khoán, đầu tư giá trị và tiền tệ."),
    ("Tiểu sử & Hồi ký", "Cuộc đời, tự truyện và nhật ký các nhân vật nổi bật."),
    ("Thiếu nhi", "Tác phẩm tuổi thơ, phiêu lưu và giáo dục dành cho thiếu niên."),
    ("Y học & Sức khỏe", "Kiến thức y khoa, giấc ngủ, dinh dưỡng và đông y."),
    ("Tâm linh & Tản văn", "Chánh niệm, chữa lành, tản văn và chiêm nghiệm cuộc sống."),
]

ALL_CATEGORIES = list(SAMPLE_CATEGORIES) + EXTRA_CATEGORIES

# Bảng màu bìa theo từng thể loại để giao diện đa dạng và dễ nhìn
CATEGORY_COLORS = {
    "Lập trình & CNTT": ["#1d3557", "#0b7285", "#264653", "#1e3a5f"],
    "Kỹ năng sống": ["#e76f51", "#d97706", "#c2410c", "#b45309"],
    "Văn học": ["#6d597a", "#7f5539", "#5c4d7d", "#8d5b4c"],
    "Kinh tế & Quản trị": ["#2a6f97", "#014f86", "#1d4ed8", "#0369a1"],
    "Khoa học & Đời sống": ["#0096c7", "#0f766e", "#0284c7", "#0d9488"],
    "Lịch sử & Văn hóa": ["#8d6a3f", "#78350f", "#92400e", "#6b4423"],
    "Văn học Việt Nam": ["#9b2226", "#ae2012", "#7f1d1d", "#9a3412"],
    "Văn học nước ngoài": ["#3d405b", "#4a4e69", "#22223b", "#4338ca"],
    "Trinh thám & Kinh dị": ["#212529", "#343a40", "#495057", "#3f1d38"],
    "Khoa học viễn tưởng & Giả tưởng": ["#5b21b6", "#4c1d95", "#6d28d9", "#312e81"],
    "Tâm lý học": ["#be185d", "#9d174d", "#831843", "#701a75"],
    "Triết học": ["#334155", "#475569", "#1e293b", "#57534e"],
    "Tài chính & Đầu tư": ["#15803d", "#166534", "#14532d", "#047857"],
    "Tiểu sử & Hồi ký": ["#0e7490", "#155e75", "#164e63", "#3b82f6"],
    "Thiếu nhi": ["#ea580c", "#0284c7", "#16a34a", "#ca8a04"],
    "Y học & Sức khỏe": ["#059669", "#0891b2", "#0f766e", "#10b981"],
    "Tâm linh & Tản văn": ["#6b705c", "#7c6a58", "#588157", "#7e6b8f"],
}

# Định dạng: (title, author, category, publish_year, origin, extra_tags)
REAL_BOOKS = [
    # --- 1. Lập trình & CNTT (14) ---
    ("Clean Code", "Robert C. Martin", "Lập trình & CNTT", 2008, "Nước ngoài", "mã sạch, lập trình, agile"),
    ("The Clean Coder", "Robert C. Martin", "Lập trình & CNTT", 2011, "Nước ngoài", "nghề lập trình, kỹ năng phần mềm"),
    ("Clean Architecture", "Robert C. Martin", "Lập trình & CNTT", 2017, "Nước ngoài", "kiến trúc phần mềm, solid"),
    ("The Pragmatic Programmer", "David Thomas & Andrew Hunt", "Lập trình & CNTT", 1999, "Nước ngoài", "lập trình thực dụng, kỹ thuật phần mềm"),
    ("Design Patterns", "Erich Gamma, Richard Helm, Ralph Johnson & John Vlissides", "Lập trình & CNTT", 1994, "Nước ngoài", "mẫu thiết kế, oop, gof"),
    ("Refactoring", "Martin Fowler", "Lập trình & CNTT", 1999, "Nước ngoài", "tái cấu trúc mã, chất lượng code"),
    ("Code Complete", "Steve McConnell", "Lập trình & CNTT", 1993, "Nước ngoài", "phát triển phần mềm, lập trình"),
    ("Introduction to Algorithms", "Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest & Clifford Stein", "Lập trình & CNTT", 1990, "Nước ngoài", "thuật toán, cấu trúc dữ liệu, clrs"),
    ("Designing Data-Intensive Applications", "Martin Kleppmann", "Lập trình & CNTT", 2017, "Nước ngoài", "hệ thống phân tán, cơ sở dữ liệu, backend"),
    ("Head First Design Patterns", "Eric Freeman & Elisabeth Robson", "Lập trình & CNTT", 2004, "Nước ngoài", "design patterns, hướng đối tượng"),
    ("Don't Make Me Think", "Steve Krug", "Lập trình & CNTT", 2000, "Nước ngoài", "ux, thiết kế web, giao diện"),
    ("Cracking the Coding Interview", "Gayle Laakmann McDowell", "Lập trình & CNTT", 2008, "Nước ngoài", "phỏng vấn, thuật toán, nghề dev"),
    ("The Mythical Man-Month", "Frederick P. Brooks Jr.", "Lập trình & CNTT", 1975, "Nước ngoài", "quản lý dự án phần mềm, kinh điển"),
    ("Deep Learning", "Ian Goodfellow, Yoshua Bengio & Aaron Courville", "Lập trình & CNTT", 2016, "Nước ngoài", "học sâu, trí tuệ nhân tạo, ai"),

    # --- 2. Kỹ năng sống (14: 5 VN + 9 NN) ---
    ("Đắc nhân tâm", "Dale Carnegie", "Kỹ năng sống", 1936, "Nước ngoài", "giao tiếp, ứng xử, kinh điển, mỹ"),
    ("Quẳng gánh lo đi và vui sống", "Dale Carnegie", "Kỹ năng sống", 1948, "Nước ngoài", "giảm lo âu, sống tích cực, mỹ"),
    ("Atomic Habits - Thay đổi tí hon hiệu quả bất ngờ", "James Clear", "Kỹ năng sống", 2018, "Nước ngoài", "thói quen, kỷ luật, phát triển bản thân"),
    ("7 thói quen hiệu quả", "Stephen R. Covey", "Kỹ năng sống", 1989, "Nước ngoài", "hiệu suất, lãnh đạo bản thân, mỹ"),
    ("Deep Work - Làm ra làm, chơi ra chơi", "Cal Newport", "Kỹ năng sống", 2016, "Nước ngoài", "tập trung sâu, năng suất, mỹ"),
    ("Đời ngắn đừng ngủ dài", "Robin Sharma", "Kỹ năng sống", 2006, "Nước ngoài", "cảm hứng sống, phát triển bản thân"),
    ("Nhà lãnh đạo không chức danh", "Robin Sharma", "Kỹ năng sống", 2010, "Nước ngoài", "lãnh đạo, sự nghiệp"),
    ("Nghệ thuật tinh tế của việc đếch quan tâm", "Mark Manson", "Kỹ năng sống", 2016, "Nước ngoài", "tư duy, cân bằng cuộc sống, mỹ"),
    ("Khéo ăn nói sẽ có được thiên hạ", "Trác Nhã", "Kỹ năng sống", None, "Nước ngoài", "giao tiếp, ứng xử, trung quốc"),
    ("Tuổi trẻ đáng giá bao nhiêu", "Rosie Nguyễn", "Kỹ năng sống", 2016, "Việt Nam", "tuổi trẻ, tự học, trải nghiệm"),
    ("Cà phê cùng Tony", "Tony Buổi Sáng", "Kỹ năng sống", None, "Việt Nam", "tuổi trẻ, lập nghiệp, tản văn"),
    ("Trên đường băng", "Tony Buổi Sáng", "Kỹ năng sống", None, "Việt Nam", "sinh viên, khởi nghiệp, cảm hứng"),
    ("Đúng việc", "Giản Tư Trung", "Kỹ năng sống", 2015, "Việt Nam", "giáo dục, tư duy, nghề nghiệp"),
    ("Tôi tự học", "Nguyễn Duy Cần", "Kỹ năng sống", None, "Việt Nam", "tự học, rèn luyện, kinh điển"),

    # --- 3. Văn học (10: cổ điển & thơ Việt Nam) ---
    ("Truyện Kiều", "Nguyễn Du", "Văn học", None, "Việt Nam", "thơ nôm, kinh điển, trung đại"),
    ("Lục Vân Tiên", "Nguyễn Đình Chiểu", "Văn học", None, "Việt Nam", "thơ nôm, nam bộ, kinh điển"),
    ("Chinh phụ ngâm", "Đặng Trần Côn & Đoàn Thị Điểm", "Văn học", None, "Việt Nam", "ngâm khúc, trung đại"),
    ("Cung oán ngâm khúc", "Nguyễn Gia Thiều", "Văn học", None, "Việt Nam", "ngâm khúc, cổ điển"),
    ("Hoàng Lê nhất thống chí", "Ngô gia văn phái", "Văn học", None, "Việt Nam", "tiểu thuyết chương hồi, lịch sử"),
    ("Bình Ngô đại cáo", "Nguyễn Trãi", "Văn học", 1428, "Việt Nam", "cáo, trung đại, lịch sử"),
    ("Nhật ký trong tù", "Hồ Chí Minh", "Văn học", None, "Việt Nam", "thơ, đường luật, lịch sử"),
    ("Thơ Hàn Mặc Tử", "Hàn Mặc Tử", "Văn học", None, "Việt Nam", "thơ mới, lãng mạn"),
    ("Lỡ bước sang ngang", "Nguyễn Bính", "Văn học", None, "Việt Nam", "thơ mới, đồng quê"),
    ("Tự hát", "Xuân Quỳnh", "Văn học", None, "Việt Nam", "thơ hiện đại, tình yêu"),

    # --- 4. Văn học Việt Nam (18) ---
    ("Số đỏ", "Vũ Trọng Phụng", "Văn học Việt Nam", 1938, "Việt Nam", "hiện thực phê phán, trào phúng, kinh điển"),
    ("Giông tố", "Vũ Trọng Phụng", "Văn học Việt Nam", 1937, "Việt Nam", "hiện thực phê phán, tiểu thuyết"),
    ("Tắt đèn", "Ngô Tất Tố", "Văn học Việt Nam", 1937, "Việt Nam", "hiện thực phê phán, nông dân"),
    ("Chí Phèo", "Nam Cao", "Văn học Việt Nam", None, "Việt Nam", "hiện thực, truyện ngắn, kinh điển"),
    ("Lão Hạc", "Nam Cao", "Văn học Việt Nam", None, "Việt Nam", "hiện thực, truyện ngắn"),
    ("Sống mòn", "Nam Cao", "Văn học Việt Nam", None, "Việt Nam", "hiện thực, tiểu thuyết"),
    ("Bỉ vỏ", "Nguyên Hồng", "Văn học Việt Nam", None, "Việt Nam", "hiện thực, tiểu thuyết"),
    ("Những ngày thơ ấu", "Nguyên Hồng", "Văn học Việt Nam", None, "Việt Nam", "hồi ký, hiện thực"),
    ("Bước đường cùng", "Nguyễn Công Hoan", "Văn học Việt Nam", None, "Việt Nam", "hiện thực phê phán, nông dân"),
    ("Lá ngọc cành vàng", "Nguyễn Công Hoan", "Văn học Việt Nam", 1939, "Việt Nam", "hiện thực, tiểu thuyết"),
    ("Vang bóng một thời", "Nguyễn Tuân", "Văn học Việt Nam", 1940, "Việt Nam", "tùy bút, truyện ngắn, kinh điển"),
    ("Gió lạnh đầu mùa", "Thạch Lam", "Văn học Việt Nam", 1937, "Việt Nam", "tự lực văn đoàn, truyện ngắn"),
    ("Nắng trong vườn", "Thạch Lam", "Văn học Việt Nam", 1938, "Việt Nam", "tự lực văn đoàn, truyện ngắn"),
    ("Hà Nội băm sáu phố phường", "Thạch Lam", "Văn học Việt Nam", 1943, "Việt Nam", "tùy bút, hà nội, ẩm thực"),
    ("Nỗi buồn chiến tranh", "Bảo Ninh", "Văn học Việt Nam", 1991, "Việt Nam", "chiến tranh, tiểu thuyết đương đại"),
    ("Bến không chồng", "Dương Hướng", "Văn học Việt Nam", 1990, "Việt Nam", "nông thôn, hậu chiến, tiểu thuyết"),
    ("Cánh đồng bất tận", "Nguyễn Ngọc Tư", "Văn học Việt Nam", 2005, "Việt Nam", "nam bộ, truyện ngắn đương đại"),
    ("Búp sen xanh", "Sơn Tùng", "Văn học Việt Nam", 1982, "Việt Nam", "tiểu thuyết lịch sử, bác hồ"),

    # --- 5. Văn học nước ngoài (22) ---
    ("Nhà giả kim", "Paulo Coelho", "Văn học nước ngoài", 1988, "Nước ngoài", "brazil, triết lý, kinh điển"),
    ("Cây cam ngọt của tôi", "José Mauro de Vasconcelos", "Văn học nước ngoài", 1968, "Nước ngoài", "brazil, cảm động, kinh điển"),
    ("Giết con chim nhại", "Harper Lee", "Văn học nước ngoài", 1960, "Nước ngoài", "mỹ, kinh điển, công lý"),
    ("Những người khốn khổ", "Victor Hugo", "Văn học nước ngoài", 1862, "Nước ngoài", "pháp, kinh điển, nhân văn"),
    ("Tội ác và hình phạt", "Fyodor Dostoevsky", "Văn học nước ngoài", 1866, "Nước ngoài", "nga, tâm lý, kinh điển"),
    ("Anh em nhà Karamazov", "Fyodor Dostoevsky", "Văn học nước ngoài", 1880, "Nước ngoài", "nga, triết học, kinh điển"),
    ("Chiến tranh và hòa bình", "Lev Tolstoy", "Văn học nước ngoài", 1869, "Nước ngoài", "nga, sử thi, kinh điển"),
    ("Anna Karenina", "Lev Tolstoy", "Văn học nước ngoài", 1877, "Nước ngoài", "nga, kinh điển, tình yêu"),
    ("Kiêu hãnh và định kiến", "Jane Austen", "Văn học nước ngoài", 1813, "Nước ngoài", "anh, lãng mạn, kinh điển"),
    ("Jane Eyre", "Charlotte Brontë", "Văn học nước ngoài", 1847, "Nước ngoài", "anh, kinh điển, nữ quyền"),
    ("Đồi gió hú", "Emily Brontë", "Văn học nước ngoài", 1847, "Nước ngoài", "anh, lãng mạn, kinh điển"),
    ("Đại gia Gatsby", "F. Scott Fitzgerald", "Văn học nước ngoài", 1925, "Nước ngoài", "mỹ, kinh điển, tiểu thuyết"),
    ("Bá tước Monte Cristo", "Alexandre Dumas", "Văn học nước ngoài", 1844, "Nước ngoài", "pháp, phiêu lưu, kinh điển"),
    ("Rừng Na Uy", "Haruki Murakami", "Văn học nước ngoài", 1987, "Nước ngoài", "nhật bản, hiện đại, thanh xuân"),
    ("Kafka bên bờ biển", "Haruki Murakami", "Văn học nước ngoài", 2002, "Nước ngoài", "nhật bản, hiện thực huyền ảo"),
    ("Trăm năm cô đơn", "Gabriel García Márquez", "Văn học nước ngoài", 1967, "Nước ngoài", "colombia, hiện thực huyền ảo, nobel"),
    ("Ông già và biển cả", "Ernest Hemingway", "Văn học nước ngoài", 1952, "Nước ngoài", "mỹ, nobel, kinh điển"),
    ("Bắt trẻ đồng xanh", "J. D. Salinger", "Văn học nước ngoài", 1951, "Nước ngoài", "mỹ, tuổi mới lớn, kinh điển"),
    ("Cuốn theo chiều gió", "Margaret Mitchell", "Văn học nước ngoài", 1936, "Nước ngoài", "mỹ, lịch sử, tình cảm"),
    ("Người đua diều", "Khaled Hosseini", "Văn học nước ngoài", 2003, "Nước ngoài", "afghanistan, tình bạn, cảm động"),
    ("Ngàn mặt trời rực rỡ", "Khaled Hosseini", "Văn học nước ngoài", 2007, "Nước ngoài", "afghanistan, gia đình, phụ nữ"),
    ("Sống", "Dư Hoa", "Văn học nước ngoài", 1993, "Nước ngoài", "trung quốc, bi kịch, cảm động"),

    # --- 6. Kinh tế & Quản trị (12) ---
    ("Từ tốt đến vĩ đại (Good to Great)", "Jim Collins", "Kinh tế & Quản trị", 2001, "Nước ngoài", "quản trị, chiến lược, doanh nghiệp"),
    ("Khởi nghiệp tinh gọn (The Lean Startup)", "Eric Ries", "Kinh tế & Quản trị", 2011, "Nước ngoài", "khởi nghiệp, startup, mvp"),
    ("Từ 0 đến 1 (Zero to One)", "Peter Thiel & Blake Masters", "Kinh tế & Quản trị", 2014, "Nước ngoài", "khởi nghiệp, đổi mới sáng tạo"),
    ("Thế lưỡng nan của nhà sáng tạo", "Clayton M. Christensen", "Kinh tế & Quản trị", 1997, "Nước ngoài", "đổi mới sáng tạo, chiến lược"),
    ("Chiến lược đại dương xanh", "W. Chan Kim & Renée Mauborgne", "Kinh tế & Quản trị", 2005, "Nước ngoài", "chiến lược, kinh doanh, cạnh tranh"),
    ("Gian nan chồng chất gian nan", "Ben Horowitz", "Kinh tế & Quản trị", 2014, "Nước ngoài", "ceo, khởi nghiệp, quản trị"),
    ("Nguyên lý (Principles)", "Ray Dalio", "Kinh tế & Quản trị", 2017, "Nước ngoài", "quản trị, nguyên tắc, lãnh đạo"),
    ("Kinh tế học hài hước (Freakonomics)", "Steven D. Levitt & Stephen J. Dubner", "Kinh tế & Quản trị", 2005, "Nước ngoài", "kinh tế học, đời sống"),
    ("Quốc gia khởi nghiệp", "Dan Senor & Saul Singer", "Kinh tế & Quản trị", 2009, "Nước ngoài", "israel, khởi nghiệp, kinh tế"),
    ("Của cải của các dân tộc", "Adam Smith", "Kinh tế & Quản trị", 1776, "Nước ngoài", "kinh tế học cổ điển, kinh điển"),
    ("Kinh tế học hành vi (Misbehaving)", "Richard H. Thaler", "Kinh tế & Quản trị", 2015, "Nước ngoài", "kinh tế học hành vi, nobel"),
    ("Cú hích (Nudge)", "Richard H. Thaler & Cass R. Sunstein", "Kinh tế & Quản trị", 2008, "Nước ngoài", "kinh tế học hành vi, quyết định"),

    # --- 7. Tài chính & Đầu tư (11) ---
    ("Tâm lý học về tiền", "Morgan Housel", "Tài chính & Đầu tư", 2020, "Nước ngoài", "tài chính cá nhân, hành vi, đầu tư"),
    ("Cha giàu cha nghèo", "Robert T. Kiyosaki", "Tài chính & Đầu tư", 1997, "Nước ngoài", "tài chính cá nhân, tư duy tài chính"),
    ("Nhà đầu tư thông minh", "Benjamin Graham", "Tài chính & Đầu tư", 1949, "Nước ngoài", "đầu tư giá trị, chứng khoán, kinh điển"),
    ("Cổ phiếu thường, lợi nhuận phi thường", "Philip A. Fisher", "Tài chính & Đầu tư", 1958, "Nước ngoài", "chứng khoán, đầu tư tăng trưởng"),
    ("Trên đỉnh Phố Wall", "Peter Lynch", "Tài chính & Đầu tư", 1989, "Nước ngoài", "chứng khoán, quỹ đầu tư, phố wall"),
    ("Bước đi ngẫu nhiên trên phố Wall", "Burton G. Malkiel", "Tài chính & Đầu tư", 1973, "Nước ngoài", "đầu tư chỉ số, chứng khoán"),
    ("Người giàu có nhất thành Babylon", "George S. Clason", "Tài chính & Đầu tư", 1926, "Nước ngoài", "tiết kiệm, tài chính cá nhân, kinh điển"),
    ("Chiến tranh tiền tệ", "Song Hongbing", "Tài chính & Đầu tư", 2007, "Nước ngoài", "tiền tệ, ngân hàng, lịch sử tài chính"),
    ("Bí mật tư duy triệu phú", "T. Harv Eker", "Tài chính & Đầu tư", 2005, "Nước ngoài", "tư duy tài chính, làm giàu"),
    ("Thiên nga đen", "Nassim Nicholas Taleb", "Tài chính & Đầu tư", 2007, "Nước ngoài", "rủi ro, xác suất, tài chính"),
    ("Phương pháp đầu tư Warren Buffett", "Robert G. Hagstrom", "Tài chính & Đầu tư", 1994, "Nước ngoài", "warren buffett, đầu tư giá trị"),

    # --- 8. Khoa học & Đời sống (12) ---
    ("Lược sử thời gian", "Stephen Hawking", "Khoa học & Đời sống", 1988, "Nước ngoài", "vật lý, vũ trụ học, thiên văn"),
    ("Vũ trụ (Cosmos)", "Carl Sagan", "Khoa học & Đời sống", 1980, "Nước ngoài", "thiên văn, vũ trụ, khoa học"),
    ("Gen vị kỷ (The Selfish Gene)", "Richard Dawkins", "Khoa học & Đời sống", 1976, "Nước ngoài", "sinh học tiến hóa, di truyền"),
    ("Nguồn gốc các loài", "Charles Darwin", "Khoa học & Đời sống", 1859, "Nước ngoài", "tiến hóa, sinh học, kinh điển"),
    ("Lược sử vạn vật", "Bill Bryson", "Khoa học & Đời sống", 2003, "Nước ngoài", "khoa học phổ thông, lịch sử khoa học"),
    ("Vũ trụ trong vỏ hạt dẻ", "Stephen Hawking", "Khoa học & Đời sống", 2001, "Nước ngoài", "vật lý lượng tử, không thời gian"),
    ("Thế giới bị quỷ ám", "Carl Sagan", "Khoa học & Đời sống", 1995, "Nước ngoài", "tư duy khoa học, hoài nghi"),
    ("Vật lý thiên văn cho người bận rộn", "Neil deGrasse Tyson", "Khoa học & Đời sống", 2017, "Nước ngoài", "thiên văn, vật lý, phổ thông"),
    ("Mùa xuân im lặng", "Rachel Carson", "Khoa học & Đời sống", 1962, "Nước ngoài", "môi trường, sinh thái, kinh điển"),
    ("Súng, vi trùng và thép", "Jared Diamond", "Khoa học & Đời sống", 1997, "Nước ngoài", "nhân học, lịch sử, văn minh"),
    ("Homo Deus: Lược sử tương lai", "Yuval Noah Harari", "Khoa học & Đời sống", 2015, "Nước ngoài", "tương lai, công nghệ, nhân loại"),
    ("21 bài học cho thế kỷ 21", "Yuval Noah Harari", "Khoa học & Đời sống", 2018, "Nước ngoài", "thế kỷ 21, ai, xã hội"),

    # --- 9. Lịch sử & Văn hóa (12: 6 VN + 6 NN) ---
    ("Sapiens: Lược sử loài người", "Yuval Noah Harari", "Lịch sử & Văn hóa", 2011, "Nước ngoài", "lịch sử nhân loại, tiến hóa, bán chạy"),
    ("Con đường tơ lụa", "Peter Frankopan", "Lịch sử & Văn hóa", 2015, "Nước ngoài", "lịch sử thế giới, giao thương"),
    ("Sử ký", "Tư Mã Thiên", "Lịch sử & Văn hóa", None, "Nước ngoài", "trung quốc, cổ đại, kinh điển"),
    ("SPQR: Lịch sử La Mã cổ đại", "Mary Beard", "Lịch sử & Văn hóa", 2015, "Nước ngoài", "la mã cổ đại, lịch sử thế giới"),
    ("Những nền văn minh thế giới", "Will Durant", "Lịch sử & Văn hóa", None, "Nước ngoài", "văn minh, lịch sử, triết học"),
    ("Hoa Cúc và Thanh Gươm", "Ruth Benedict", "Lịch sử & Văn hóa", 1946, "Nước ngoài", "nhật bản, văn hóa, nhân học"),
    ("Việt Nam sử lược", "Trần Trọng Kim", "Lịch sử & Văn hóa", 1920, "Việt Nam", "lịch sử việt nam, thông sử, kinh điển"),
    ("Đại Việt sử ký toàn thư", "Ngô Sĩ Liên & sử thần triều Lê", "Lịch sử & Văn hóa", None, "Việt Nam", "chính sử, đại việt, kinh điển"),
    ("Việt Nam phong tục", "Phan Kế Bính", "Lịch sử & Văn hóa", 1915, "Việt Nam", "văn hóa, phong tục, việt nam"),
    ("Sử Việt - 12 khúc tráng ca", "Dũng Phan", "Lịch sử & Văn hóa", None, "Việt Nam", "lịch sử việt nam, phong kiến"),
    ("Lịch sử Việt Nam từ nguồn gốc đến giữa thế kỷ XX", "Lê Thành Khôi", "Lịch sử & Văn hóa", None, "Việt Nam", "lịch sử việt nam, nghiên cứu"),
    ("Văn minh Việt Nam", "Nguyễn Văn Huyên", "Lịch sử & Văn hóa", None, "Việt Nam", "văn hóa, dân tộc học, việt nam"),

    # --- 10. Trinh thám & Kinh dị (14: 1 VN + 13 NN) ---
    ("Phía sau nghi can X", "Higashino Keigo", "Trinh thám & Kinh dị", 2005, "Nước ngoài", "nhật bản, trinh thám, galileo"),
    ("Bạch dạ hành", "Higashino Keigo", "Trinh thám & Kinh dị", 1999, "Nước ngoài", "nhật bản, trinh thám, tâm lý"),
    ("Điều kỳ diệu của tiệm tạp hóa Namiya", "Higashino Keigo", "Trinh thám & Kinh dị", 2012, "Nước ngoài", "nhật bản, kỳ ảo, ấm áp"),
    ("Mười người da đen nhỏ", "Agatha Christie", "Trinh thám & Kinh dị", 1939, "Nước ngoài", "anh, trinh thám, kinh điển"),
    ("Án mạng trên chuyến tàu tốc hành phương Đông", "Agatha Christie", "Trinh thám & Kinh dị", 1934, "Nước ngoài", "anh, poirot, trinh thám"),
    ("Con chó của dòng họ Baskervilles", "Arthur Conan Doyle", "Trinh thám & Kinh dị", 1902, "Nước ngoài", "sherlock holmes, anh, trinh thám"),
    ("Chiếc nhẫn tình cờ", "Arthur Conan Doyle", "Trinh thám & Kinh dị", 1887, "Nước ngoài", "sherlock holmes, trinh thám, kinh điển"),
    ("Mật mã Da Vinci", "Dan Brown", "Trinh thám & Kinh dị", 2003, "Nước ngoài", "mỹ, bí ẩn, lịch sử"),
    ("Thiên thần và ác quỷ", "Dan Brown", "Trinh thám & Kinh dị", 2000, "Nước ngoài", "mỹ, bí ẩn, robert langdon"),
    ("Sự im lặng của bầy cừu", "Thomas Harris", "Trinh thám & Kinh dị", 1988, "Nước ngoài", "mỹ, kinh dị, tâm lý tội phạm"),
    ("Cô gái có hình xăm rồng", "Stieg Larsson", "Trinh thám & Kinh dị", 2005, "Nước ngoài", "thụy điển, trinh thám, millennium"),
    ("Cô gái mất tích (Gone Girl)", "Gillian Flynn", "Trinh thám & Kinh dị", 2012, "Nước ngoài", "mỹ, tâm lý, giật gân"),
    ("Tỏa sáng (The Shining)", "Stephen King", "Trinh thám & Kinh dị", 1977, "Nước ngoài", "mỹ, kinh dị, kinh điển"),
    ("Vàng và máu", "Thế Lữ", "Trinh thám & Kinh dị", None, "Việt Nam", "kinh dị, đường rừng, việt nam"),

    # --- 11. Khoa học viễn tưởng & Giả tưởng (14) ---
    ("Harry Potter và Hòn đá Phù thủy", "J. K. Rowling", "Khoa học viễn tưởng & Giả tưởng", 1997, "Nước ngoài", "anh, phù thủy, giả tưởng"),
    ("Harry Potter và Phòng chứa Bí mật", "J. K. Rowling", "Khoa học viễn tưởng & Giả tưởng", 1998, "Nước ngoài", "anh, phù thủy, giả tưởng"),
    ("Anh chàng Hobbit", "J. R. R. Tolkien", "Khoa học viễn tưởng & Giả tưởng", 1937, "Nước ngoài", "anh, trung địa, giả tưởng"),
    ("Chúa tể những chiếc nhẫn: Hiệp hội nhẫn thần", "J. R. R. Tolkien", "Khoa học viễn tưởng & Giả tưởng", 1954, "Nước ngoài", "anh, sử thi, giả tưởng"),
    ("Xứ cát (Dune)", "Frank Herbert", "Khoa học viễn tưởng & Giả tưởng", 1965, "Nước ngoài", "mỹ, sci-fi, kinh điển"),
    ("Tam thể", "Lưu Từ Hân", "Khoa học viễn tưởng & Giả tưởng", 2008, "Nước ngoài", "trung quốc, sci-fi, hugo"),
    ("Khu rừng tối", "Lưu Từ Hân", "Khoa học viễn tưởng & Giả tưởng", 2008, "Nước ngoài", "trung quốc, sci-fi, tam thể"),
    ("Nền móng (Foundation)", "Isaac Asimov", "Khoa học viễn tưởng & Giả tưởng", 1951, "Nước ngoài", "mỹ, sci-fi, kinh điển"),
    ("1984", "George Orwell", "Khoa học viễn tưởng & Giả tưởng", 1949, "Nước ngoài", "anh, phản địa đàng, kinh điển"),
    ("Trại súc vật", "George Orwell", "Khoa học viễn tưởng & Giả tưởng", 1945, "Nước ngoài", "anh, ngụ ngôn, phản địa đàng"),
    ("Thế giới mới tươi đẹp", "Aldous Huxley", "Khoa học viễn tưởng & Giả tưởng", 1932, "Nước ngoài", "anh, phản địa đàng, sci-fi"),
    ("451 độ F", "Ray Bradbury", "Khoa học viễn tưởng & Giả tưởng", 1953, "Nước ngoài", "mỹ, phản địa đàng, sci-fi"),
    ("Trò chơi vương quyền", "George R. R. Martin", "Khoa học viễn tưởng & Giả tưởng", 1996, "Nước ngoài", "mỹ, giả tưởng sử thi, fantasy"),
    ("Đấu trường sinh tử", "Suzanne Collins", "Khoa học viễn tưởng & Giả tưởng", 2008, "Nước ngoài", "mỹ, phản địa đàng, thanh thiếu niên"),

    # --- 12. Tâm lý học (12: 3 VN + 9 NN) ---
    ("Tư duy nhanh và chậm", "Daniel Kahneman", "Tâm lý học", 2011, "Nước ngoài", "nhận thức, thiên kiến, nobel"),
    ("Đi tìm lẽ sống", "Viktor E. Frankl", "Tâm lý học", 1946, "Nước ngoài", "tâm lý trị liệu, ý nghĩa sống, kinh điển"),
    ("Những đòn tâm lý trong thuyết phục", "Robert B. Cialdini", "Tâm lý học", 1984, "Nước ngoài", "thuyết phục, hành vi, xã hội"),
    ("Tâm lý học đám đông", "Gustave Le Bon", "Tâm lý học", 1895, "Nước ngoài", "pháp, xã hội học, kinh điển"),
    ("Trí tuệ xúc cảm (EQ)", "Daniel Goleman", "Tâm lý học", 1995, "Nước ngoài", "cảm xúc, lãnh đạo, eq"),
    ("Hướng nội (Quiet)", "Susan Cain", "Tâm lý học", 2012, "Nước ngoài", "tính cách, hướng nội, tâm lý"),
    ("Tâm lý học tội phạm", "Stanton E. Samenow", "Tâm lý học", None, "Nước ngoài", "hành vi, tội phạm, tâm lý"),
    ("Dám bị ghét", "Ichiro Kishimi & Fumitake Koga", "Tâm lý học", 2013, "Nước ngoài", "nhật bản, adler, triết lý sống"),
    ("Tâm lý học - Phác họa chân dung kẻ phạm tội", "Diệp Hồng Vũ", "Tâm lý học", None, "Nước ngoài", "trung quốc, tâm lý tội phạm"),
    ("Cảm xúc là kẻ thù số một của thành công", "Lê Thẩm Dương", "Tâm lý học", None, "Việt Nam", "cảm xúc, quản trị bản thân"),
    ("Điểm đến của cuộc đời", "Đặng Hoàng Giang", "Tâm lý học", None, "Việt Nam", "xã hội, tâm lý, nhân văn"),
    ("Thiện, Ác và Smartphone", "Đặng Hoàng Giang", "Tâm lý học", None, "Việt Nam", "xã hội học, mạng xã hội, việt nam"),

    # --- 13. Triết học (11) ---
    ("Thế giới của Sophie", "Jostein Gaarder", "Triết học", 1991, "Nước ngoài", "na uy, lịch sử triết học, tiểu thuyết"),
    ("Suy tưởng (Meditations)", "Marcus Aurelius", "Triết học", None, "Nước ngoài", "khắc kỷ, la mã, cổ đại"),
    ("Cộng hòa (The Republic)", "Plato", "Triết học", None, "Nước ngoài", "hy lạp cổ đại, chính trị, triết học"),
    ("Đạo đức học Nicomacheus", "Aristotle", "Triết học", None, "Nước ngoài", "hy lạp cổ đại, đạo đức, kinh điển"),
    ("Quân vương (The Prince)", "Niccolò Machiavelli", "Triết học", 1532, "Nước ngoài", "ý, chính trị, kinh điển"),
    ("Zarathustra đã nói như thế", "Friedrich Nietzsche", "Triết học", 1883, "Nước ngoài", "đức, triết học hiện đại"),
    ("Binh pháp Tôn Tử", "Tôn Tử", "Triết học", None, "Nước ngoài", "trung quốc cổ đại, chiến lược"),
    ("Đạo đức kinh", "Lão Tử", "Triết học", None, "Nước ngoài", "đạo gia, trung quốc cổ đại"),
    ("Luận ngữ", "Khổng Tử", "Triết học", None, "Nước ngoài", "nho gia, trung quốc cổ đại"),
    ("Phương pháp luận", "René Descartes", "Triết học", 1637, "Nước ngoài", "pháp, duy lý, triết học"),
    ("Bàn về tự do", "John Stuart Mill", "Triết học", 1859, "Nước ngoài", "anh, tự do, chính trị"),

    # --- 14. Tiểu sử & Hồi ký (11: 3 VN + 8 NN) ---
    ("Steve Jobs", "Walter Isaacson", "Tiểu sử & Hồi ký", 2011, "Nước ngoài", "apple, công nghệ, tiểu sử"),
    ("Chất Michelle (Becoming)", "Michelle Obama", "Tiểu sử & Hồi ký", 2018, "Nước ngoài", "hồi ký, mỹ, truyền cảm hứng"),
    ("Gã nghiện giày (Shoe Dog)", "Phil Knight", "Tiểu sử & Hồi ký", 2016, "Nước ngoài", "nike, khởi nghiệp, hồi ký"),
    ("Được học (Educated)", "Tara Westover", "Tiểu sử & Hồi ký", 2018, "Nước ngoài", "giáo dục, tự truyện, nghị lực"),
    ("Khi hơi thở hóa thinh không", "Paul Kalanithi", "Tiểu sử & Hồi ký", 2016, "Nước ngoài", "y khoa, hồi ký, cảm động"),
    ("Nhật ký Anne Frank", "Anne Frank", "Tiểu sử & Hồi ký", 1947, "Nước ngoài", "nhật ký, thế chiến 2, kinh điển"),
    ("Tôi là Malala", "Malala Yousafzai", "Tiểu sử & Hồi ký", 2013, "Nước ngoài", "nobel hòa bình, giáo dục, hồi ký"),
    ("Đường dài tới tự do", "Nelson Mandela", "Tiểu sử & Hồi ký", 1994, "Nước ngoài", "nam phi, tự truyện, lịch sử"),
    ("Nhật ký Đặng Thùy Trâm", "Đặng Thùy Trâm", "Tiểu sử & Hồi ký", 2005, "Việt Nam", "nhật ký, bác sĩ, chiến tranh"),
    ("Tôi đi học", "Nguyễn Ngọc Ký", "Tiểu sử & Hồi ký", None, "Việt Nam", "tự truyện, nghị lực, giáo dục"),
    ("Hồi ký Nguyễn Hiến Lê", "Nguyễn Hiến Lê", "Tiểu sử & Hồi ký", None, "Việt Nam", "hồi ký, học giả, việt nam"),

    # --- 15. Thiếu nhi (14: 7 VN + 7 NN) ---
    ("Dế Mèn phiêu lưu ký", "Tô Hoài", "Thiếu nhi", 1941, "Việt Nam", "kinh điển, phiêu lưu, thiếu nhi việt nam"),
    ("Đất rừng phương Nam", "Đoàn Giỏi", "Thiếu nhi", 1957, "Việt Nam", "nam bộ, phiêu lưu, kinh điển"),
    ("Tuổi thơ dữ dội", "Phùng Quán", "Thiếu nhi", 1988, "Việt Nam", "lịch sử, thiếu nhi, cảm động"),
    ("Cho tôi xin một vé đi tuổi thơ", "Nguyễn Nhật Ánh", "Thiếu nhi", 2008, "Việt Nam", "tuổi thơ, học trò, bán chạy"),
    ("Tôi thấy hoa vàng trên cỏ xanh", "Nguyễn Nhật Ánh", "Thiếu nhi", 2010, "Việt Nam", "tuổi thơ, phú yên, cảm động"),
    ("Mắt biếc", "Nguyễn Nhật Ánh", "Thiếu nhi", 1990, "Việt Nam", "tuổi học trò, tình cảm, việt nam"),
    ("Cô gái đến từ hôm qua", "Nguyễn Nhật Ánh", "Thiếu nhi", 1989, "Việt Nam", "tuổi học trò, việt nam"),
    ("Hoàng tử bé", "Antoine de Saint-Exupéry", "Thiếu nhi", 1943, "Nước ngoài", "pháp, triết lý, kinh điển"),
    ("Không gia đình", "Hector Malot", "Thiếu nhi", 1878, "Nước ngoài", "pháp, phiêu lưu, cảm động"),
    ("Totto-chan bên cửa sổ", "Kuroyanagi Tetsuko", "Thiếu nhi", 1981, "Nước ngoài", "nhật bản, giáo dục, hồi ký"),
    ("Charlie và nhà máy sôcôla", "Roald Dahl", "Thiếu nhi", 1964, "Nước ngoài", "anh, kỳ ảo, thiếu nhi"),
    ("Matilda", "Roald Dahl", "Thiếu nhi", 1988, "Nước ngoài", "anh, hài hước, thiếu nhi"),
    ("Những cuộc phiêu lưu của Tom Sawyer", "Mark Twain", "Thiếu nhi", 1876, "Nước ngoài", "mỹ, phiêu lưu, kinh điển"),
    ("Pippi Tất Dài", "Astrid Lindgren", "Thiếu nhi", 1945, "Nước ngoài", "thụy điển, thiếu nhi, hài hước"),

    # --- 16. Y học & Sức khỏe (9: 2 VN + 7 NN) ---
    ("Sao chúng ta lại ngủ (Why We Sleep)", "Matthew Walker", "Y học & Sức khỏe", 2017, "Nước ngoài", "giấc ngủ, thần kinh, sức khỏe"),
    ("Khi cơ thể lên tiếng (The Body Keeps the Score)", "Bessel van der Kolk", "Y học & Sức khỏe", 2014, "Nước ngoài", "chấn thương tâm lý, y khoa"),
    ("Hơi thở (Breath)", "James Nestor", "Y học & Sức khỏe", 2020, "Nước ngoài", "hô hấp, sức khỏe, khoa học"),
    ("Ai rồi cũng phải chết (Being Mortal)", "Atul Gawande", "Y học & Sức khỏe", 2014, "Nước ngoài", "y khoa, lão hóa, nhân văn"),
    ("Sống khỏe sống thọ (Outlive)", "Peter Attia & Bill Gifford", "Y học & Sức khỏe", 2023, "Nước ngoài", "tuổi thọ, dinh dưỡng, vận động"),
    ("Bảo vệ thực phẩm (In Defense of Food)", "Michael Pollan", "Y học & Sức khỏe", 2008, "Nước ngoài", "dinh dưỡng, ẩm thực, sức khỏe"),
    ("Nhân tố enzyme", "Hiromi Shinya", "Y học & Sức khỏe", 2005, "Nước ngoài", "nhật bản, tiêu hóa, sức khỏe"),
    ("Những cây thuốc và vị thuốc Việt Nam", "Đỗ Tất Lợi", "Y học & Sức khỏe", None, "Việt Nam", "dược liệu, đông y, việt nam"),
    ("Hải Thượng y tông tâm lĩnh", "Lê Hữu Trác", "Y học & Sức khỏe", None, "Việt Nam", "y học cổ truyền, việt nam, kinh điển"),

    # --- 17. Tâm linh & Tản văn (10: 6 VN + 4 NN) ---
    ("Hiểu về trái tim", "Minh Niệm", "Tâm linh & Tản văn", 2011, "Việt Nam", "chữa lành, tâm lý, việt nam"),
    ("Muôn kiếp nhân sinh", "Nguyên Phong", "Tâm linh & Tản văn", 2020, "Việt Nam", "tâm linh, nhân quả, bán chạy"),
    ("An lạc từng bước chân", "Thích Nhất Hạnh", "Tâm linh & Tản văn", None, "Việt Nam", "chánh niệm, thiền, bình an"),
    ("Đường xưa mây trắng", "Thích Nhất Hạnh", "Tâm linh & Tản văn", None, "Việt Nam", "phật giáo, lịch sử, tâm linh"),
    ("Hương rừng Cà Mau", "Sơn Nam", "Tâm linh & Tản văn", None, "Việt Nam", "nam bộ, tản văn, văn hóa"),
    ("Khói trời lộng lẫy", "Nguyễn Ngọc Tư", "Tâm linh & Tản văn", None, "Việt Nam", "nam bộ, truyện ngắn, tản văn"),
    ("Hành trình về phương Đông", "Baird T. Spalding (Nguyên Phong phóng tác)", "Tâm linh & Tản văn", None, "Nước ngoài", "phương đông, tâm linh, triết lý"),
    ("Bước chậm lại giữa thế gian vội vã", "Hae Min", "Tâm linh & Tản văn", 2012, "Nước ngoài", "hàn quốc, chữa lành, tĩnh lặng"),
    ("Yêu những điều không hoàn hảo", "Hae Min", "Tâm linh & Tản văn", 2016, "Nước ngoài", "hàn quốc, chữa lành, tâm lý"),
    ("Ikigai - Đi tìm lý do thức dậy mỗi sáng", "Héctor García & Francesc Miralles", "Tâm linh & Tản văn", 2016, "Nước ngoài", "nhật bản, sống khỏe, triết lý"),
]


def seed():
    init_db()
    conn = get_db_connection()
    cur = conn.cursor()

    # 1. Thêm các thể loại còn thiếu
    cat_map = {r["name"]: r["id"] for r in cur.execute("SELECT id, name FROM categories").fetchall()}
    added_cats = 0
    for name, desc in ALL_CATEGORIES:
        if name not in cat_map:
            cur.execute("INSERT INTO categories (name, description) VALUES (?, ?)", (name, desc))
            added_cats += 1
    conn.commit()
    if added_cats:
        print(f"Đã thêm {added_cats} thể loại mới.")

    cat_map = {r["name"]: r["id"] for r in cur.execute("SELECT id, name FROM categories").fetchall()}

    # 2. Lấy danh sách sách đã có để tránh chèn trùng
    existing = {
        (r["title"].strip().lower(), r["author"].strip().lower())
        for r in cur.execute("SELECT title, author FROM books").fetchall()
    }

    rng = random.Random(42)  # Giữ lượt xem & màu bìa đồng nhất giữa Turso và SQLite local
    to_insert = []

    for title, author, category, year, origin, extra_tags in REAL_BOOKS:
        if category not in cat_map:
            raise ValueError(f"Không tìm thấy thể loại: {category}")
        key = (title.strip().lower(), author.strip().lower())
        if key in existing:
            continue
        existing.add(key)

        color_pool = CATEGORY_COLORS.get(category, ["#2c3e50"])
        color = rng.choice(color_pool)
        views = rng.randint(15, 650)

        year_text = f" (Xuất bản lần đầu: {year})" if year else ""
        desc = f"Tác phẩm {origin.lower()} thuộc thể loại {category} của tác giả {author}{year_text}."
        content = f"{title}\nTác giả: {author}\nThể loại: {category}\n\nNội dung minh họa phục vụ dữ liệu thư viện e-book."
        tags = f"{origin.lower()}, {category.lower()}, {extra_tags}"

        to_insert.append((title, author, cat_map[category], desc, content, color, views, year, tags))

    if not to_insert:
        print("Không có sách mới cần thêm (toàn bộ dữ liệu đã tồn tại).")
        conn.close()
        return

    # 3. Nạp theo từng lô nhỏ để tránh timeout 15 giây của Turso
    for i in range(0, len(to_insert), BATCH_SIZE):
        batch = to_insert[i:i + BATCH_SIZE]
        cur.executemany(
            """INSERT INTO books (title, author, category_id, description, content,
                                  cover_color, views, publish_year, tags)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            batch,
        )
        conn.commit()
        print(f"Đã thêm {min(i + BATCH_SIZE, len(to_insert))}/{len(to_insert)} cuốn...")

    total_books = cur.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    total_cats = cur.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    conn.close()
    print(f"Hoàn tất! Hiện có {total_cats} thể loại và {total_books} cuốn sách.")


if __name__ == "__main__":
    seed()