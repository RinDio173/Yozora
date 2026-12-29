import compact,compile_db
from layout import Record,Path,CACHE
compact.compact()
import chinese
chinese.generate()
compile_db.compile_db(Path('build')/CACHE)
