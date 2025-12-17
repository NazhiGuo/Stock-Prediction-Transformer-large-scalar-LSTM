<template>
  <div class="chart-container">
    <h2>{{ companyName }} Stock Price Trend and Prediction</h2>
    
    <div class="input-control">
      <label for="symbol-select">Select Stock Symbol:</label>
      <select id="symbol-select" v-model="inputSymbol" :disabled="loadingSymbols">
        <option v-if="loadingSymbols" disabled value="">Loading company list...</option>
        <option v-else-if="symbolOptions.length === 0" disabled value="">No company data found</option>
        <option 
          v-else
          v-for="option in symbolOptions" 
          :key="option.symbol" 
          :value="option.symbol"
        >
          {{ option.symbol }} - {{ option.name }}
        </option>
      </select>
      <button @click="loadNewData" :disabled="loading || loadingSymbols">
        {{ loading ? 'Loading...' : 'Load Chart' }}
      </button>
    </div>

    <div v-if="loading" class="message loading-message">Data Loading...</div>
    <div v-else-if="error" class="error-message message">Load Failed: {{ error }}</div>
    
    <div v-else>
      <canvas ref="chartCanvas"></canvas>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue';
import axios from 'axios';
import { Chart, registerables } from 'chart.js';
import 'chartjs-adapter-date-fns'; 

Chart.register(...registerables);

const API_BASE_URL = 'http://127.0.0.1:5000/api';

// --- State Variables ---
const symbolOptions = ref([]); 
const loadingSymbols = ref(true); 
const companyName = ref('Loading...');
const loading = ref(true);
const error = ref(null);
const chartCanvas = ref(null);
let chartInstance = null;
const inputSymbol = ref('AAPL'); 

// --- Utility Functions ---
const fixedDelay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

const destroyChart = () => {
    if (chartInstance) {
        chartInstance.destroy();
        chartInstance = null;
    }
};

const fetchAvailableSymbols = async () => {
    loadingSymbols.value = true;
    try {
        const response = await axios.get(`${API_BASE_URL}/symbols`);
        const symbols = response.data.symbols;
        
        symbolOptions.value = symbols;
        
        if (symbols.length > 0) {
            inputSymbol.value = symbols[0].symbol;
        }
    } catch (err) {
        console.error("Failed to fetch symbol list:", err);
        error.value = "Failed to load company list. Please ensure backend is running."; 
    } finally {
        loadingSymbols.value = false;
    }
};


// --- Core Function: Fetch data and Render Chart ---
const fetchDataAndRenderChart = async (symbol) => {
    destroyChart(); 
    loading.value = true;
    error.value = null;

    try {
        const API_URL = `${API_BASE_URL}/stock_data?symbol=${symbol}`;
        
        // 1. 发起数据请求 (异步操作 1)
        const responsePromise = axios.get(API_URL);
        
        // 2. 强制引入 3000 毫秒（3 秒）的延迟 (异步操作 2)
        const delayPromise = fixedDelay(3000);

        // 3. 同时等待数据请求和延迟 Promise 完成
        const [response] = await Promise.all([responsePromise, delayPromise]);
        
        const data = response.data;
        
        // 4. 开始渲染逻辑
        loading.value = false; 
        await nextTick(); 
        
        if (!chartCanvas.value) {
             throw new Error("Fatal Error: Canvas element is not ready after DOM update."); 
        }

        const displaySymbol = data.symbol ? data.symbol : symbol.toUpperCase();
        companyName.value = `${data.company} (${displaySymbol})`;
        
        const historical = data.historical_data;
        const predicted = data.predicted_data;
        
        // Data Formatting for Chart.js
        const historicalDataPoints = historical.map(d => ({ x: d.date, y: d.price }));
        const lastHistoricalPoint = historicalDataPoints[historicalDataPoints.length - 1];
        
        const predictedDataPoints = [
            ...(lastHistoricalPoint ? [{ x: lastHistoricalPoint.x, y: lastHistoricalPoint.y }] : []), 
            ...predicted.map(d => ({ x: d.date, y: d.price }))
        ];

        const ctx = chartCanvas.value.getContext('2d');
        
        chartInstance = new Chart(ctx, {
            type: 'line', 
            data: {
                datasets: [
                    {
                        label: 'Actual Price (USD)',
                        data: historicalDataPoints,
                        borderColor: '#00FFFF', // 霓虹青色
                        backgroundColor: 'rgba(0, 255, 255, 0.1)', // 青色填充
                        tension: 0.4,
                        pointRadius: 0,
                        fill: 'origin',
                        spanGaps: true 
                    },
                    {
                        label: 'Predicted Price (USD)',
                        data: predictedDataPoints,
                        borderColor: '#FF00FF', // 霓虹品红
                        borderDash: [8, 4],
                        tension: 0.4,
                        pointRadius: 0,
                        fill: false,
                        spanGaps: true 
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                // 配置图表背景色，匹配深色主题
                backgroundColor: '#1C1C1C', 
                plugins: {
                    legend: {
                        labels: { 
                            usePointStyle: true,
                            color: '#E0FFFF', // 浅色图例文本
                        }
                    }
                },
                scales: {
                    x: {
                        type: 'time', 
                        time: {
                            unit: 'month',
                            tooltipFormat: 'yyyy-MM-dd',
                            displayFormats: {
                                day: 'MMM dd',
                                month: 'yyyy-MM',
                            }
                        },
                        title: { display: true, text: 'Date', color: '#E0FFFF' }, // 浅色轴标题
                        grid: { color: 'rgba(255, 255, 255, 0.1)' }, // 浅色网格线
                        ticks: { color: '#E0FFFF' } // 浅色刻度标签
                    },
                    y: {
                        title: { display: true, text: 'Price (USD)', color: '#E0FFFF' }, // 浅色轴标题
                        grid: { color: 'rgba(255, 255, 255, 0.1)' }, // 浅色网格线
                        ticks: { color: '#E0FFFF' } // 浅色刻度标签
                    }
                }
            }
        });

    } catch (err) {
        console.error("Chart Render/Data Error:", err);
        error.value = `Chart rendering failed: ${err.message}`;
        loading.value = false; 
    }
};

const loadNewData = () => {
    if (inputSymbol.value) {
        fetchDataAndRenderChart(inputSymbol.value);
    }
};

// --- Lifecycle Hooks ---
onMounted(async () => {
    // 设置全局背景色
    document.body.style.backgroundColor = '#121212';
    
    await fetchAvailableSymbols();
    if (inputSymbol.value) {
        fetchDataAndRenderChart(inputSymbol.value);
    }
});

onBeforeUnmount(() => {
    destroyChart();
    // 清理全局背景色
    document.body.style.backgroundColor = '';
});
</script>

<style scoped>
/* ---------------------------------------------------- */
/* 科技感深色主题样式 */
/* ---------------------------------------------------- */

/* 容器和全局样式 */
.chart-container {
    max-width: 900px;
    margin: 40px auto;
    padding: 30px;
    background-color: #1C1C1C; /* 深灰色背景 */
    border: 1px solid #00FFFF; /* 霓虹青色边框 */
    border-radius: 10px;
    /* 发光效果 */
    box-shadow: 0 0 15px rgba(0, 255, 255, 0.4), 0 0 5px rgba(0, 255, 255, 0.2); 
    color: #E0FFFF; /* 浅色文本 */
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    transition: box-shadow 0.3s;
}

/* 标题 */
h2 {
    text-align: center;
    color: #00FFFF; /* 霓虹青色标题 */
    text-shadow: 0 0 5px rgba(0, 255, 255, 0.8);
    margin-bottom: 25px;
    font-weight: 500;
}

/* 输入控制区 */
.input-control {
    display: flex;
    gap: 15px;
    margin-bottom: 25px;
    align-items: center;
}

.input-control label {
    font-weight: bold;
    min-width: 150px;
}

/* 下拉框样式 */
.input-control select {
    padding: 10px 12px;
    border: 1px solid #00FFFF;
    border-radius: 6px;
    flex-grow: 1;
    background-color: #2D2D2D; /* 比容器更深的背景色 */
    color: #E0FFFF;
    appearance: none; /* 移除默认下拉箭头 */
    box-shadow: inset 0 0 5px rgba(0, 255, 255, 0.1);
    cursor: pointer;
    transition: all 0.2s;
}

.input-control select:hover {
    box-shadow: inset 0 0 8px rgba(0, 255, 255, 0.3);
}

.input-control select:focus {
    outline: none;
    border-color: #00FFFF;
    box-shadow: 0 0 8px rgba(0, 255, 255, 0.6);
}

/* 按钮样式 */
.input-control button {
    padding: 10px 20px;
    background-color: #00FFFF; /* 霓虹青色按钮 */
    color: #121212; /* 深色文本，高对比度 */
    border: none;
    border-radius: 6px;
    cursor: pointer;
    font-weight: bold;
    box-shadow: 0 0 10px rgba(0, 255, 255, 0.5); /* 按钮发光 */
    transition: background-color 0.3s, box-shadow 0.3s;
}

.input-control button:hover:not(:disabled) {
    background-color: #00E0E0;
    box-shadow: 0 0 15px rgba(0, 255, 255, 0.8);
}

.input-control button:disabled {
    background-color: #333;
    color: #777;
    cursor: not-allowed;
    box-shadow: none;
}

/* 消息和错误样式 */
.message {
    text-align: center;
    padding: 20px;
    border-radius: 6px;
    margin-top: 20px;
    font-size: 1.1em;
}

.loading-message {
    background-color: #2D2D2D;
    color: #00FFFF;
    border: 1px solid #00FFFF;
    box-shadow: 0 0 8px rgba(0, 255, 255, 0.4);
}

.error-message {
    background-color: #401010; /* 深红色背景 */
    color: #FF6666; /* 柔和红色文本 */
    border: 1px solid #FF0000;
    box-shadow: 0 0 10px rgba(255, 0, 0, 0.5);
}
</style>