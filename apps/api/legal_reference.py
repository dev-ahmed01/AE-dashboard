"""Editable Emlen legal HTML references; not approved Accom policies."""
from pathlib import Path
from bs4 import BeautifulSoup
SOURCE_REPO = 'https://github.com/dev-ahmed01/AE-dashboard/blob/main/apps/api/legal/'
LEGAL_DIR = Path(__file__).resolve().parent / 'legal'
LEGAL_SLUGS = ["privacy-policy","terms-of-use","payment-policy","house-rules","equal-opportunity-statement","meeting-policy","internet-access-tos"]
LEGAL_SOURCE_HTML = {
    slug: str(BeautifulSoup((LEGAL_DIR / (slug + '.html')).read_text(encoding='utf-8'), 'html.parser').main)
    for slug in LEGAL_SLUGS
}


def _text(node):
    # Preserve paragraph and list boundaries without executing or rendering HTML.
    parts=[]
    for item in node.find_all(['p','li','h2','h3','h4','tr']):
        if item.find_parent(['li','p','tr']) is not None:
            continue
        value=item.get_text(' ',strip=True)
        for link in item.find_all('a',href=True):
            href=link['href']
            if href.startswith(('https://','mailto:')) and href not in value:
                value+=' ('+href+')'
        if value:parts.append(('• ' if item.name=='li' else '')+value)
    return '\n\n'.join(parts) or node.get_text(' ',strip=True)

def source_policy(slug):
    soup=BeautifulSoup(LEGAL_SOURCE_HTML[slug],'html.parser')
    sections=[]
    for node in soup.main.find_all(recursive=False):
        if node.name=='details':
            heading=node.find('summary')
            content=node.find('div',class_='content')
            sections.append({'heading':heading.get_text(' ',strip=True) if heading else '', 'body':_text(content or node)})
        elif node.name=='div' and 'intro' in node.get('class',[]):
            sections.append({'heading':'','body':_text(node)})
        elif node.name=='p' and 'date' in node.get('class',[]):
            sections.append({'heading':'','body':node.get_text(' ',strip=True)})
    faqs=[]
    for item in soup.select('section[data-legal-faq] details'):
        question=item.find('summary')
        answer=item.find('div',class_='content')
        if question and answer and question.get_text(strip=True) and _text(answer):
            faqs.append({'question':question.get_text(' ',strip=True),'answer':_text(answer)})
    return {'slug':slug,'title':soup.h1.get_text(' ',strip=True),'sections':sections,'faqs':faqs,'source_url':SOURCE_REPO+slug+'.html','reference_only':True,'source_incomplete':slug=='equal-opportunity-statement'}
