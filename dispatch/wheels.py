"""Acquire ordinary library sources without installing or importing them."""
from base import *
from urllib.request import urlopen
import concurrent.futures as cf
NAMES="""boltons more-itertools toolz funcy pydash python-utils iteration-utilities moretools
humanize humanfriendly hurry.filesize naturalsize inflect inflection pluralizer python-slugify
unidecode text-unidecode anyascii ftfy emoji titlecase case-converter stringcase pyhumps
python-string-utils textdistance editdistance jellyfish python-Levenshtein fuzzywuzzy
simplejson marshmallow python-dateutil arrow pendulum parsedatetime isodate pytz
dateparser dateutils python-utils tzlocal timespan pytimeparse osmnx networkx
sympy mpmath fractions mathutils numpy-financial numpy-quaternion statistics
biopython nltk textblob markdown markdown2 mistune html2text bleach beautifulsoup4
tinycss2 webcolors colour colormath colorspacious cssutils matplotlib seaborn
pint quantities geopy haversine geographiclib shapely pyproj polyline mercantile
pygeohash validators email-validator phonenumbers stdnum python-stdnum isbnlib
packaging semver semantic-version bumpversion pathspec pathvalidate platformdirs
tomli toml ruamel.yaml jsonpointer jsonpath-ng six attrs bidict frozendict
cachetools sortedcontainers sortedcollections intervaltree anytree treelib
tabulate prettytable wcwidth click typer rich docopt pygments python-dotenv
sqlparse sqlglot sqlalchemy peewee pony pandas polars petl toolz-utils
asttokens astor parso astroid libcst redbaron radon decorator wrapt
symspellpy wordfreq sqlitedict bitstring bitarray bitmath bitstruct python-utils
construct wheel pyparsing lark textwrap3 jellyfish roman num2words numexpr
statistics stumpy morecantile python-benedict glom jmespath yamlpath deepdiff
pytz-deprecation-shim bolton-statistics sortedcontainers itertools-recipes
portion python-intervals natsort attrs-strict enum-tools infix pause
pygments babel docutils sphinx markupsafe jinja2 weasyprint reportlab
rdflib rdflib-jsonld isoduration pycountry python-tabulate calendarweek
flask werkzeug bottle yarl furl multidict uritemplate python-frontmatter
pydantic six-utils frozendict openpyxl xlsxwriter PyPDF2 pypdf pdfminer.six
beautifulsoup4 latexcodec pylatexenc wrapt attrs tablib delorean timezonefinder
babel texttable mathparse pymatgen pymdown-extensions configobj python-box
hypothesis pytest coverage black isort jinja2-time joblib statsmodels scikit-learn
scikit-image astropy einops seaborn tensorflow-probability patsy scipy
squarify webencodings pydantic-extra-types python-chess chess music21
pydub tinytag mutagen miditoolkit python-docx python-pptx xlrd docx2txt
pydot graphviz pygraphviz pyecharts altair bokeh openpyxl
jaraco.text jaraco.collections jaraco.functools jaraco.itertools jaraco.context
jaraco.classes jaraco.path jaraco.util jaraco.timing jaraco.math
ubelt xdoctest kwarray kwimage pint-pandas pint-xarray compact-json
python-crontab croniter parsedatetime python-utils wrapt lazy-object-proxy
pyexcel pygal pygal-maps-world slugify html5lib python-slugify pint pint-pandas""".split()
def download(folder):
    folder.mkdir(exist_ok=True)
    past=old()
    def fetch(name):
        try:
            meta=json.load(urlopen('https://pypi.org/pypi/'+name+'/json',timeout=15))
            refs=meta['info']['project_urls'] or {}
            paths=[p.lower().split('github.com/')[-1].rstrip('/').split('/') for p in refs.values() if 'github.com/' in p.lower()]
            repos=Counter('/'.join(x[:2]).removesuffix('.git') for x in paths if len(x)>=2)
            if not repos:return
            repo=repos.most_common(1)[0][0]
            if repo in past or repo.split('/')[-1] in past:return
            files=[i for i in meta['urls'] if i['filename'].endswith('none-any.whl') and i['size']<7000000]
            if not files:return
            f=files[0]
            entry=(folder/(name+'.json'))
            if entry.exists():return
            raw=urlopen(f['url'],timeout=35).read()
            assert hashlib.sha256(raw).hexdigest()==f['digests']['sha256']
            (folder/f['filename']).write_bytes(raw)
            entry.write_text(json.dumps([repo,f['filename'],f['url'],f['digests']['sha256']]))
        except Exception as e:print(name,type(e).__name__,flush=True)
    with cf.ThreadPoolExecutor(8) as e:list(e.map(fetch,sorted(set(NAMES))))
    print(len(list(folder.glob('*.whl'))))
if __name__=='__main__':download(Path(sys.argv[1]))
