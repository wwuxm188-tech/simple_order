import streamlit as st
import pandas as pd
import json
import requests

# -------------------------- 固定参数 --------------------------
CLOTH_COST = 15.9    # 衣服成本（元/件）
FREIGHT_BACK = 2.99  # 运费回款默认值（美元）

# -------------------------- 实时汇率获取（稳定API） --------------------------
@st.cache_data(ttl=3600)  # 1小时自动刷新
def get_real_time_rate():
    try:
        response = requests.get("https://api.exchangerate-api.com/v4/latest/USD", timeout=3)
        return round(response.json()["rates"]["CNY"], 4)
    except:
        return 6.85

# -------------------------- 页面配置 --------------------------
st.set_page_config(page_title="订单利润计算器", layout="wide")
st.title("📦 跨境订单利润计算工具")

# -------------------------- 侧边栏：汇率+推广成本 --------------------------
with st.sidebar:
    st.header("⚙️ 系统设置")
    # 实时汇率
    real_rate = get_real_time_rate()
    exchange_rate = st.number_input("美元兑人民币汇率", value=real_rate, step=0.01)
    st.success(f"✅ 实时汇率：{real_rate}")
    st.divider()
    
    # 固定成本展示
    st.markdown(f"**衣服成本**：{CLOTH_COST} 元/件")
    st.divider()

    # 新增：推广成本输入框
    promotion_cost = st.number_input("推广总成本（元）", value=0.0, step=10.0)
    st.divider()
    st.header("💰 最终净利润")
    # 占位符：后续计算总利润-推广成本
    final_profit_placeholder = st.empty()

# -------------------------- 上传文件 --------------------------
uploaded_file = st.file_uploader("上传JSON订单文件", type="json")

if uploaded_file is not None:
    try:
        # 1. 解析JSON数据
        data = json.load(uploaded_file)
        df = pd.DataFrame(data)

        # 2. 数据类型转换
        df["小计"] = df["小计"].astype(float)
        df["运费金额"] = df["运费金额"].astype(float)
        df["数量"] = df["数量"].astype(int)

        # 3. 核心计算
        # 新增：成本 = 数量 × 衣服成本
        df["成本"] = df["数量"] * CLOTH_COST
        # 运费回款规则
        df["运费回款(美元)"] = df["数量"].apply(lambda x: 0 if x >= 7 else FREIGHT_BACK)
        # 运费结余
        df["运费结余(元)"] = (df["运费回款(美元)"] - df["运费金额"]) * exchange_rate
        # 真实利润
        df["真实利润(元)"] = df["小计"] - df["成本"] + df["运费结余(元)"]

        # 4. 调整字段顺序：成本放在小计后面
        show_df = df[[
            "订单号", "站点", "订单状态", "数量", "SKC", "订单创建时间",
            "单价", "小计", "成本",  # 小计后紧跟成本
            "运费金额", "运费回款(美元)", "运费结余(元)", "真实利润(元)"
        ]].copy()
        show_df.rename(columns={"运费金额": "运费金额(美元)"}, inplace=True)

        # 5. 展示订单明细
        st.subheader("✅ 订单明细")
        st.dataframe(show_df, use_container_width=True, height=400)

        # 6. 总计统计（新增总成本）
        total_real_profit = round(show_df["真实利润(元)"].sum(), 2)
        total = {
            "总订单数": len(show_df),
            "总商品数量": show_df["数量"].sum(),
            "总小计": round(show_df["小计"].sum(), 2),
            "总成本": round(show_df["成本"].sum(), 2),  # 新增总计成本
            "总运费金额(美元)": round(show_df["运费金额(美元)"].sum(), 2),
            "总运费回款(美元)": round(show_df["运费回款(美元)"].sum(), 2),
            "总运费结余(元)": round(show_df["运费结余(元)"].sum(), 2),
            "总真实利润(元)": total_real_profit
        }
        st.subheader("📊 总计统计")
        st.dataframe(pd.DataFrame([total]), use_container_width=True)

        # 7. 侧边栏计算：最终净利润 = 总真实利润 - 推广成本
        final_profit = total_real_profit - promotion_cost
        final_profit_placeholder.metric(label="扣除推广后净利润", value=f"{final_profit:.2f} 元")

    except Exception as e:
        st.error(f"数据处理错误：{str(e)}")
else:
    st.info("👆 请上传JSON格式的订单文件")