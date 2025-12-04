from flask import Blueprint, request, jsonify
from app.scraper import fetch_news, fetch_debug

api_bp = Blueprint('api', __name__)

@api_bp.get('/api/scrape')
def scrape():
    kw = request.args.get('kw', '')
    if not kw:
        return jsonify({'error': 'kw required'}), 400
    cookie = request.args.get('cookie')
    render_q = request.args.get('render')
    render = None
    if render_q is not None:
        render = render_q in ('1', 'true', 'True')
    data = fetch_news(kw, cookie=cookie, render=render)
    items = []
    for it in data:
        items.append({
            '标题': it.get('title', ''),
            '概要': it.get('summary', ''),
            '封面': it.get('cover', ''),
            '原始URL': it.get('original_url') or it.get('url', ''),
            '来源': it.get('source', ''),
        })
    return jsonify({'keyword': kw, 'count': len(items), 'items': items})

@api_bp.post('/api/scrape')
def scrape_post():
    payload = request.get_json(silent=True) or {}
    kw = payload.get('kw', '')
    if not kw:
        return jsonify({'error': 'kw required'}), 400
    cookie = payload.get('cookie')
    render = payload.get('render')
    data = fetch_news(kw, cookie=cookie, render=render)
    items = []
    for it in data:
        items.append({
            '标题': it.get('title', ''),
            '概要': it.get('summary', ''),
            '封面': it.get('cover', ''),
            '原始URL': it.get('original_url') or it.get('url', ''),
            '来源': it.get('source', ''),
        })
    return jsonify({'keyword': kw, 'count': len(items), 'items': items})

@api_bp.get('/api/scrape_debug')
def scrape_debug():
    kw = request.args.get('kw', '')
    cookie = request.args.get('cookie')
    info = fetch_debug(kw or '', cookie=cookie)
    return jsonify(info)

