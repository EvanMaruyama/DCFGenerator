import yfinance as yf
import pandas as pd
import math
import numpy_financial as npf


def getLatest(series):
    first_index = series.first_valid_index()
    return series[first_index]



def dcf(ticker):


    tickerdata = yf.Ticker(ticker.upper())
    ten_year_treasury_yield = yf.Ticker("^TNX")
    income_statement = tickerdata.income_stmt
    balance_sheet = tickerdata.balance_sheet
    cash_flow = tickerdata.cash_flow


    try:
        interest_expenses = 0 if math.isnan(income_statement.loc["Interest Expense"].iloc[0])  else income_statement.loc["Interest Expense"].iloc[0]
        tax_provision = 0 if math.isnan(income_statement.loc["Tax Provision"].iloc[0]) else income_statement.loc["Tax Provision"].iloc[0]
        free_cash_flow = 0 if math.isnan(cash_flow.loc["Free Cash Flow"].iloc[0]) else cash_flow.loc["Free Cash Flow"].iloc[0]
        ebit = 0 if math.isnan(income_statement.loc["Pretax Income"].iloc[0])  else income_statement.loc["Pretax Income"].iloc[0]
        cash = 0 if math.isnan(balance_sheet.loc["Cash And Cash Equivalents"].iloc[0])  else balance_sheet.loc["Cash And Cash Equivalents"].iloc[0]
        current_debt = 0 if math.isnan(balance_sheet.loc["Current Debt"].iloc[0])  else balance_sheet.loc["Current Debt"].iloc[0]
        longterm_debt = 0 if math.isnan(balance_sheet.loc["Long Term Debt"].iloc[0])  else balance_sheet.loc["Long Term Debt"].iloc[0]
    except:
        return "No balance sheet data"

    cost_of_debt = interest_expenses/(current_debt + longterm_debt)
    effective_tax_rate = tax_provision/ebit
    cost_of_debt_post_tax = cost_of_debt * (1-effective_tax_rate)

    try:
        risk_free_rate = ten_year_treasury_yield.info["regularMarketDayHigh"]/100
    except:
        return "Yahoo Finance API is currently down on Yahoo's side. ECMG can't fix this so we just have to wait 1"
    
    try:
        beta = tickerdata.info["beta"]
    except:
        return "No Beta available"
    
    cost_of_equity = risk_free_rate +(beta * .085 - risk_free_rate)
    debt = longterm_debt + current_debt
    market_cap = tickerdata.info["marketCap"]
    total = debt + market_cap
    weight_of_debt = debt/total
    weight_of_equity = market_cap/total
    wacc = float((weight_of_debt*cost_of_debt_post_tax) + (weight_of_equity * cost_of_equity))

    waccstr = str(round(wacc*100, 2)) + "%"
    years = 5

    try:
        analysis = tickerdata.analyst_price_targets
        current = analysis.get("current")
        median = analysis.get("median")

        growth_rate = ((median - current)/current)

    except:
        return "Yahoo Finance API is currently down on Yahoo's side. ECMG can't fix this so we just have to wait 2"

    # try:
    #     growth_str = str(analyst_growth_estimates[analyst_growth_estimates['Growth Estimates'] == 'Next 5 Years (per annum)'][ticker].iloc[0])
    # except:
    #     return "No Growth Rate Available"
    
    # try:
    #     growth_rate = round(float(growth_str.rstrip('%'))/100,4)
    # except:
    #     return "No Growth Rate Available" + growth_str
    
    future_free_cash_flows = []
    future_free_cash_flows.append(free_cash_flow * (1+growth_rate))
    
    for i in range(1, years):
        future_free_cash_flows.append(future_free_cash_flows[i-1] * growth_rate)

    perp_growth = .025
    perp_growth_str = "2.5%"
    current_ev = tickerdata.info["enterpriseValue"]
    present_value_free_cash_flow = npf.npv(wacc, [0]+future_free_cash_flows)
    terminal_value = current_ev - present_value_free_cash_flow
    enterprise_value = terminal_value *(1+wacc)**years
    equity_value = enterprise_value + cash - debt
    shares = tickerdata.info["sharesOutstanding"]
    intrinsic_value = round(equity_value/shares,2)
    currentprice = round(yf.download(str(ticker) ,period='30d', auto_adjust=False)["Adj Close"].iloc[-1].iloc[0],2)
    upside = str(round((intrinsic_value-currentprice)/(currentprice)*100,2)) + "%"
    if intrinsic_value > currentprice:
        rating = "Buy"
    else:
        rating = "Sell"

    output = """
    Current Price: $%s
    Intrisnic Value: $%s
    Upside: %s
    Rating: %s
    -----------
    WACC: %s
    Analyst 5-year growth rate: %s
    """

    df_data = pd.DataFrame(data=
                           {"Ticker": [str(ticker)],
                            "Interest Expense": interest_expenses,
                           "Tax Provision": tax_provision,
                           "Free Cash Flow (Year 0)": free_cash_flow,
                           "Free Cash Flow (Year 1)": future_free_cash_flows[0],
                           "Free Cash Flow (Year 2)": future_free_cash_flows[1],
                           "Free Cash Flow (Year 3)": future_free_cash_flows[2],
                           "Free Cash Flow (Year 4)": future_free_cash_flows[3],
                           "Free Cash Flow (Year 5)": future_free_cash_flows[4],
                           "Current Debt": current_debt,
                           "Long Term Debt": longterm_debt,
                           "Total Debt": debt,
                           "EBIT": ebit,
                           "WACC": wacc,
                           "Market Cap": market_cap,
                           "Current Enterprise Value": current_ev,
                           "Terminal Value": terminal_value,
                           "Future Enterprise Value": enterprise_value,
                           "Future Equity Value": equity_value
                           },
                           )
    
    strTicker = str(ticker)


    # path = None
    # df_data.to_csv(f'{path}/{strTicker}_DCF_Inputs.csv', encoding='utf-8', index =False)

    return (output % (currentprice,intrinsic_value,upside,rating,waccstr,growth_rate))

print(dcf("GRBK"))