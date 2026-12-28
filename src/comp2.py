import compact,compile_db
from layout import Record,Path
compact.compact()
import chinese
chinese.generate()
compile_db.compile_db(Path('build/Yozora.bin'))
