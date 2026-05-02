from flask import Flask, render_template, request, jsonify
from outowiki import OutoWiki, WikiConfig
import os
import json
from pathlib import Path

app = Flask(__name__)

WIKI_PATH = "./test_wiki"
CONFIG_FILE = "./config.json"

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {
        "provider": "openai",
        "api_key": "",
        "model": "gpt-4",
        "base_url": "https://api.openai.com/v1"
    }

def save_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

def get_wiki(config=None):
    if config is None:
        config = load_config()
    
    if not config.get("api_key"):
        return None
    
    wiki_config = WikiConfig(
        provider=config["provider"],
        api_key=config["api_key"],
        model=config["model"],
        base_url=config.get("base_url", "https://api.openai.com/v1"),
        wiki_path=WIKI_PATH
    )
    return OutoWiki(wiki_config)

@app.route('/')
def index():
    config = load_config()
    return render_template('index.html', config=config)

@app.route('/api/config', methods=['GET', 'POST'])
def api_config():
    if request.method == 'POST':
        config = request.json
        save_config(config)
        return jsonify({"status": "success", "message": "Config saved"})
    else:
        return jsonify(load_config())

@app.route('/api/record', methods=['POST'])
def api_record():
    try:
        data = request.json
        content = data.get('content', '')
        metadata = data.get('metadata')
        
        wiki = get_wiki()
        if not wiki:
            return jsonify({"error": "API key not configured"}), 400
        
        result = wiki.record(content, metadata=metadata)
        return jsonify({
            "status": "success",
            "message": "Content recorded",
            "path": result.path if hasattr(result, 'path') else None
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/search', methods=['POST'])
def api_search():
    try:
        data = request.json
        query = data.get('query', '')
        max_results = data.get('max_results', 10)
        category_filter = data.get('category_filter')
        
        wiki = get_wiki()
        if not wiki:
            return jsonify({"error": "API key not configured"}), 400
        
        result = wiki.search(
            query, 
            max_results=max_results,
            category_filter=category_filter
        )
        
        return jsonify({
            "status": "success",
            "paths": result.paths if hasattr(result, 'paths') else [],
            "content": result.content if hasattr(result, 'content') else None
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/document/<path:doc_path>', methods=['GET'])
def api_get_document(doc_path):
    try:
        wiki = get_wiki()
        if not wiki:
            return jsonify({"error": "API key not configured"}), 400
        
        doc = wiki.get_document(doc_path)
        if doc:
            return jsonify({
                "status": "success",
                "path": doc_path,
                "content": doc.content if hasattr(doc, 'content') else str(doc)
            })
        else:
            return jsonify({"error": "Document not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/document', methods=['POST'])
def api_update_document():
    try:
        data = request.json
        path = data.get('path', '')
        content = data.get('content', '')
        
        wiki = get_wiki()
        if not wiki:
            return jsonify({"error": "API key not configured"}), 400
        
        wiki.update_document(path, content)
        return jsonify({"status": "success", "message": "Document updated"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/document', methods=['DELETE'])
def api_delete_document():
    try:
        data = request.json
        path = data.get('path', '')
        remove_backlinks = data.get('remove_backlinks', False)
        
        wiki = get_wiki()
        if not wiki:
            return jsonify({"error": "API key not configured"}), 400
        
        wiki.delete_document(path, remove_backlinks=remove_backlinks)
        return jsonify({"status": "success", "message": "Document deleted"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/categories', methods=['GET'])
def api_list_categories():
    try:
        folder = request.args.get('folder')
        
        wiki = get_wiki()
        if not wiki:
            return jsonify({"error": "API key not configured"}), 400
        
        categories = wiki.list_categories(folder=folder)
        return jsonify({
            "status": "success",
            "categories": categories if isinstance(categories, list) else []
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/documents', methods=['GET'])
def api_list_documents():
    try:
        folder = request.args.get('folder')
        
        wiki = get_wiki()
        if not wiki:
            return jsonify({"error": "API key not configured"}), 400
        
        documents = wiki.list_documents(folder=folder)
        return jsonify({
            "status": "success",
            "documents": documents if isinstance(documents, list) else []
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/wiki-structure', methods=['GET'])
def api_wiki_structure():
    try:
        wiki_path = Path(WIKI_PATH)
        if not wiki_path.exists():
            return jsonify({"status": "success", "structure": []})
        
        def get_tree(path, prefix=""):
            items = []
            for item in sorted(path.iterdir()):
                if item.name.startswith('.'):
                    continue
                rel_path = str(item.relative_to(wiki_path))
                if item.is_dir():
                    items.append({
                        "name": item.name,
                        "path": rel_path,
                        "type": "folder",
                        "children": get_tree(item, prefix + "  ")
                    })
                else:
                    items.append({
                        "name": item.name,
                        "path": rel_path,
                        "type": "file"
                    })
            return items
        
        structure = get_tree(wiki_path)
        return jsonify({"status": "success", "structure": structure})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    os.makedirs(WIKI_PATH, exist_ok=True)
    
    print("🚀 Outowiki Web GUI starting on http://localhost:7332")
    app.run(host='0.0.0.0', port=7332, debug=True)
