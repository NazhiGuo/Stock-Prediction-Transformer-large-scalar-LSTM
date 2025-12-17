# backend/app.py (新增 /api/symbols 路由)
from flask import Flask, jsonify, request
from flask_cors import CORS
import json
import os

app = Flask(__name__)
CORS(app)  # 允许跨域请求

DATA_FILE = 'stock_data.json'
DATA_PATH = os.path.join(os.path.dirname(__file__), DATA_FILE)

# ----------------------------------------------------
# 新增路由：获取所有可用的股票代码列表
# ----------------------------------------------------
@app.route('/api/symbols', methods=['GET'])
def get_available_symbols():
    if not os.path.exists(DATA_PATH):
        return jsonify({"error": f"Data file not found: {DATA_FILE}"}), 500
    
    try:
        with open(DATA_PATH, 'r', encoding='utf-8') as f:
            all_stock_data = json.load(f)
        
        # 返回 JSON 文件的所有顶层键 (即股票代码)
        symbols = list(all_stock_data.keys())
        # 返回包含符号和公司名称的对象列表
        symbol_list = []
        for sym in symbols:
            # 尝试获取公司名称，如果失败则使用 Symbol
            company_name = all_stock_data[sym].get('company', f"{sym} Stock")
            symbol_list.append({
                'symbol': sym,
                'name': company_name 
            })
            
        return jsonify({"symbols": symbol_list})
        
    except Exception as e:
        print(f"Error fetching symbols: {e}")
        return jsonify({"error": "Error fetching symbol list."}), 500

# ----------------------------------------------------
# 现有路由：获取特定股票数据
# ----------------------------------------------------
@app.route('/api/stock_data', methods=['GET'])
def get_stock_data():
    symbol = request.args.get('symbol', 'AAPL').upper()

    if not os.path.exists(DATA_PATH):
        return jsonify({"error": f"Data file not found: {DATA_FILE}"}), 500

    try:
        with open(DATA_PATH, 'r', encoding='utf-8') as f:
            all_stock_data = json.load(f)

        if symbol not in all_stock_data:
            if 'AAPL' in all_stock_data:
                symbol = 'AAPL'
            else:
                return jsonify({"error": f"Stock data for {symbol} not found in file."}), 404

        company_data = all_stock_data[symbol]
        
        return jsonify({
            "company": company_data['company'],
            "historical_data": company_data['historical_data'],
            "predicted_data": company_data['predicted_data'],
            "symbol": symbol 
        })

    except json.JSONDecodeError:
        return jsonify({"error": "Error reading or decoding stock_data.json. Check JSON formatting."}), 500
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)