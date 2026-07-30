import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
#import seaborn as sns #Prettier plots
import datetime
import math

import warnings
warnings.filterwarnings("ignore")
#rawData['TD25'][-1:]

# Datos en Bloomberg
#import blpapiwrapper as blp
import datetime as dt

#%% FUNCIONES

#def preciosBlp(lista_nemos,frecuencia, campo, inicio, fin = dt.datetime.now()):
        
#        inicio = dt.datetime.strptime(inicio, '%Y-%m-%d')
#        if type(fin) is str:
#            fin=dt.datetime.strptime(fin, '%Y-%m-%d')
#        else:
#            pass
#        precios= blp.simpleHistoryRequest(lista_nemos,campo,startDate=inicio,endDate=dt.datetime.now(),periodicity=frecuencia)
        #nemos=lista_nemos
        #d={x: x for x in lista_nemos}        
        #caps_out=blp.simpleReferenceDataRequest(d,'INDX_MARKET_CAP')        
#        return precios

#tickers=['CL1 Comdty','CO1 Comdty','DH1 Comdty','TO1 Comdty']

#especies=['WTI M1','Brent M1',' Dated Brent 1m','Dubai 1m']

#lista_nemos=sorted(assets[seccion])
#frecuencia='DAILY' # Opciones: 'DAILY', 'MONTHLY' 'WEEKLY','YEARLY'
#campo='PX_LAST' # Opciones : ['PX_OPEN','PX_HIGH','PX_LOW','PX_LAST','ADJUSTED_PREV_LAST_PRICE']
#inicio='2020-01-01'
#fin= '2021-01-30' # En Blanco para que traiga hasta el día más reciente

#Df=preciosBlp(tickers,frecuencia,campo,inicio)

def get_ffme_returns():
    """
    Load the Fama-French Dataset for the returns of the Top and Bottom Deciles by MarketCap
    """
    me_m = pd.read_csv("data/Portfolios_Formed_on_ME_monthly_EW.csv",
                       header=0, index_col=0, na_values=-99.99)
    rets = me_m[['Lo 10', 'Hi 10']]
    rets.columns = ['SmallCap', 'LargeCap']
    rets = rets/100
    rets.index = pd.to_datetime(rets.index, format="%Y%m").to_period('M')
    return rets

def get_fff_returns():
    """
    Load the Fama-French Research Factor Monthly Dataset
    """
    rets = pd.read_csv("data/F-F_Research_Data_Factors_m.csv",
                       header=0, index_col=0, na_values=-99.99)/100
    rets.index = pd.to_datetime(rets.index, format="%Y%m").to_period('M')
    return rets


def get_hfi_returns():
    """
    Load and format the EDHEC Hedge Fund Index Returns
    """
    hfi = pd.read_csv("data/edhec-hedgefundindices.csv",
                      header=0, index_col=0, parse_dates=True)
    hfi = hfi/100
    hfi.index = hfi.index.to_period('M')
    return hfi


def get_ind_file(filetype, weighting="vw", n_inds=30):
    """
    Load and format the Ken French Industry Portfolios files
    Variant is a tuple of (weighting, size) where:
        weighting is one of "ew", "vw"
        number of inds is 30 or 49
    """    
    if filetype == "returns":
        name = f"{weighting}_rets" 
        divisor = 100
    elif filetype == "nfirms":
        name = "nfirms"
        divisor = 1
    elif filetype == "size":
        name = "size"
        divisor = 1
    else:
        raise ValueError(f"filetype must be one of: returns, nfirms, size")
    
    ind = pd.read_csv(f"data/ind{n_inds}_m_{name}.csv", header=0, index_col=0, na_values=-99.99)/divisor
    ind.index = pd.to_datetime(ind.index, format="%Y%m").to_period('M')
    ind.columns = ind.columns.str.strip()
    return ind


def get_ind_returns(weighting="vw", n_inds=30):
    """
    Load and format the Ken French Industry Portfolios Monthly Returns
    """
    return get_ind_file("returns", weighting=weighting, n_inds=n_inds)


def get_ind_nfirms(n_inds=30):
    """
    Load and format the Ken French 30 Industry Portfolios Average number of Firms
    """
    return get_ind_file("nfirms", n_inds=n_inds)


def get_ind_size(n_inds=30):
    """
    Load and format the Ken French 30 Industry Portfolios Average size (market cap)
    """
    return get_ind_file("size", n_inds=n_inds)


def get_ind_market_caps(n_inds=30, weights=False):
    """
    Load the industry portfolio data and derive the market caps
    """
    ind_nfirms = get_ind_nfirms(n_inds=n_inds)
    ind_size = get_ind_size(n_inds=n_inds)
    ind_mktcap = ind_nfirms * ind_size
    if weights:
        total_mktcap = ind_mktcap.sum(axis=1)
        ind_capweight = ind_mktcap.divide(total_mktcap, axis="rows")
        return ind_capweight
    #else
    return ind_mktcap


def get_total_market_index_returns(n_inds=30):
    """
    Load the 30 industry portfolio data and derive the returns of a capweighted total market index
    """
    ind_capweight = get_ind_market_caps(n_inds=n_inds)
    ind_return = get_ind_returns(weighting="vw", n_inds=n_inds)
    total_market_return = (ind_capweight * ind_return).sum(axis="columns")
    return total_market_return

def get_yahoo_prices_and_returns(tickers='AAPL', start_date=None, end_date=None, freq='M'):
    """
    Downloads historical prices and computes returns from Yahoo Finance.

    Parameters:
        tickers (str or list): Stock ticker(s), default 'AAPL'.
        start_date (str or None): Start date in 'YYYY-MM-DD' format. Default is earliest available.
        end_date (str or None): End date in 'YYYY-MM-DD' format. Default is latest available.
        freq (str): Resampling frequency (e.g., 'M' for monthly, 'D' for daily). Default is 'M'.

    Returns:
        prices (pd.DataFrame): Resampled closing prices.
        returns (pd.DataFrame): Percentage returns based on resampled prices.
    """
    import yfinance as yf
    import pandas as pd

    if isinstance(tickers, str):
        tickers = [tickers]

    prices = yf.download(tickers, start=start_date, end=end_date)['Close']
    # If only one ticker, make sure prices is a DataFrame
    if isinstance(prices, pd.Series):
        prices = prices.to_frame()
    # Resample prices to the specified frequency (e.g., monthly)
    prices = prices.resample(freq).last()
    returns = prices.pct_change().dropna()
    return prices, returns

# Example usage:
# prices, returns = get_yahoo_prices_and_returns(['AAPL', 'MSFT'], '2020-01-01', '2023-01-01')
                         
def skewness(r):
    """
    Alternative to scipy.stats.skew()
    Computes the skewness of the supplied Series or DataFrame
    Returns a float or a Series
    """
    demeaned_r = r - r.mean()
    # use the population standard deviation, so set dof=0
    sigma_r = r.std(ddof=0)
    exp = (demeaned_r**3).mean()
    return exp/sigma_r**3


def kurtosis(r):
    """
    Alternative to scipy.stats.kurtosis()
    Computes the kurtosis of the supplied Series or DataFrame
    Returns a float or a Series
    """
    demeaned_r = r - r.mean()
    # use the population standard deviation, so set dof=0
    sigma_r = r.std(ddof=0)
    exp = (demeaned_r**4).mean()
    return exp/sigma_r**4


def compound(r):
    """
    returns the result of compounding the set of returns in r
    """
    return np.expm1(np.log1p(r).sum())

                         
def annualize_rets(r, periods_per_year):
    """
    Annualizes a set of returns
    We should infer the periods per year
    but that is currently left as an exercise
    to the reader :-)
    """
    compounded_growth = (1+r).prod()
    n_periods = r.shape[0]
    return compounded_growth**(periods_per_year/n_periods)-1


def annualize_vol(r, periods_per_year):
    """
    Annualizes the vol of a set of returns
    We should infer the periods per year
    but that is currently left as an exercise
    to the reader :-)
    """
    return r.std()*(periods_per_year**0.5)

def average_true_range(ohlcData:pd.DataFrame, lookback:int=21):
    """
    Computes the Average True Range (ATR) of a time series of prices
    Args:
        ohlcData (pd.DataFrame): DataFrame with columns 'high', 'low', and 'close'
        lookback (int): Lookback period for the ATR calculation
    Returns:
        pd.Series: Time series of ATR values
    """
    #Validates 
    if not isinstance(ohlcData, pd.DataFrame):
        raise ValueError("ohlcData debe ser un DataFrame")
    if 'high' not in ohlcData.columns or 'low' not in ohlcData.columns or 'close' not in ohlcData.columns:
        raise ValueError("El DataFrame debe tener columnas 'high', 'low' y 'close'")
    if lookback <= 0:
        raise ValueError("lookback debe ser un número positivo")
    
    high_low = ohlcData['high'] - ohlcData['low']
    high_pc = np.abs(ohlcData['high'] - ohlcData['close'].shift(1))
    low_pc = np.abs(ohlcData['low'] - ohlcData['close'].shift(1))
    tr = pd.concat([high_low, high_pc, low_pc], axis=1).max(axis=1)
    atr = tr.rolling(lookback).mean()
    return atr

def sharpe_ratio(r, riskfree_rate, periods_per_year):
    """
    Computes the annualized sharpe ratio of a set of returns
    """
    # convert the annual riskfree rate to per period
    rf_per_period = (1+riskfree_rate)**(1/periods_per_year)-1
    excess_ret = r - rf_per_period
    ann_ex_ret = annualize_rets(excess_ret, periods_per_year)
    ann_vol = annualize_vol(r, periods_per_year)
    return ann_ex_ret/ann_vol


import scipy.stats
def is_normal(r, level=0.01):
    """
    Applies the Jarque-Bera test to determine if a Series is normal or not
    Test is applied at the 1% level by default
    Returns True if the hypothesis of normality is accepted, False otherwise
    """
    if isinstance(r, pd.DataFrame):
        return r.aggregate(is_normal)
    else:
        statistic, p_value = scipy.stats.jarque_bera(r)
        return p_value > level


def drawdown(return_series: pd.Series):
    """Takes a time series of asset returns.
       returns a DataFrame with columns for
       the wealth index, 
       the previous peaks, and 
       the percentage drawdown
    """
    wealth_index = 1000*(1+return_series).cumprod()
    previous_peaks = wealth_index.cummax()
    drawdowns = (wealth_index - previous_peaks)/previous_peaks
    return pd.DataFrame({"Wealth": wealth_index, 
                         "Previous Peak": previous_peaks, 
                         "Drawdown": drawdowns})


def semideviation(r):
    """
    Returns the semideviation aka negative semideviation of r
    r must be a Series or a DataFrame, else raises a TypeError
    """
    if isinstance(r, pd.Series):
        is_negative = r < 0
        return r[is_negative].std(ddof=0)
    elif isinstance(r, pd.DataFrame):
        return r.aggregate(semideviation)
    else:
        raise TypeError("Expected r to be a Series or DataFrame")


def var_historic(r, level=5):
    """
    Returns the historic Value at Risk at a specified level
    i.e. returns the number such that "level" percent of the returns
    fall below that number, and the (100-level) percent are above
    """
    if isinstance(r, pd.DataFrame):
        return r.aggregate(var_historic, level=level)
    elif isinstance(r, pd.Series):
        return -np.percentile(r, level)
    else:
        raise TypeError("Expected r to be a Series or DataFrame")


def cvar_historic(r, level=5):
    """
    Computes the Conditional VaR of Series or DataFrame
    """
    if isinstance(r, pd.Series):
        is_beyond = r <= -var_historic(r, level=level)
        return -r[is_beyond].mean()
    elif isinstance(r, pd.DataFrame):
        return r.aggregate(cvar_historic, level=level)
    else:
        raise TypeError("Expected r to be a Series or DataFrame")


from scipy.stats import norm
def var_gaussian(r, level=5, modified=False):
    """
    Returns the Parametric Gausian VaR of a Series or DataFrame
    If "modified" is True, then the modified VaR is returned,
    using the Cornish-Fisher modification
    """
    # compute the Z score assuming it was Gaussian
    z = norm.ppf(level/100)
    if modified:
        # modify the Z score based on observed skewness and kurtosis
        s = skewness(r)
        k = kurtosis(r)
        z = (z +
                (z**2 - 1)*s/6 +
                (z**3 -3*z)*(k-3)/24 -
                (2*z**3 - 5*z)*(s**2)/36
            )
    return -(r.mean() + z*r.std(ddof=0))


def portfolio_return(weights, returns):
    """
    Computes the return on a portfolio from constituent returns and weights
    weights are a numpy array or Nx1 matrix and returns are a numpy array or Nx1 matrix
    """
    return weights.T @ returns


def portfolio_vol(weights, covmat):
    """
    Computes the vol of a portfolio from a covariance matrix and constituent weights
    weights are a numpy array or N x 1 maxtrix and covmat is an N x N matrix
    """
    vol = (weights.T @ covmat @ weights)**0.5
    return vol 


def plot_ef2(n_points, er, cov):
    """
    Plots the 2-asset efficient frontier
    """
    if er.shape[0] != 2 or er.shape[0] != 2:
        raise ValueError("plot_ef2 can only plot 2-asset frontiers")
    weights = [np.array([w, 1-w]) for w in np.linspace(0, 1, n_points)]
    rets = [portfolio_return(w, er) for w in weights]
    vols = [portfolio_vol(w, cov) for w in weights]
    ef = pd.DataFrame({
        "Returns": rets, 
        "Volatility": vols
    })
    return ef.plot.line(x="Volatility", y="Returns", style=".-")


from scipy.optimize import minimize

def minimize_vol(target_return, er, cov):
    """
    Returns the optimal weights that achieve the target return
    given a set of expected returns and a covariance matrix
    """
    n = er.shape[0]
    init_guess = np.repeat(1/n, n)
    bounds = ((0.0, 1.0),) * n # an N-tuple of 2-tuples!
    # construct the constraints
    weights_sum_to_1 = {'type': 'eq',
                        'fun': lambda weights: np.sum(weights) - 1
    }
    return_is_target = {'type': 'eq',
                        'args': (er,),
                        'fun': lambda weights, er: target_return - portfolio_return(weights,er)
    }
    weights = minimize(portfolio_vol, init_guess,
                       args=(cov,), method='SLSQP',
                       options={'disp': False},
                       constraints=(weights_sum_to_1,return_is_target),
                       bounds=bounds)
    return weights.x


def tracking_error(r_a, r_b):
    """
    Returns the Tracking Error between the two return series
    """
    return np.sqrt(((r_a - r_b)**2).sum())

                         
def msr(riskfree_rate, er, cov):
    """
    Returns the weights of the portfolio that gives you the maximum sharpe ratio
    given the riskfree rate and expected returns and a covariance matrix
    """
    n = er.shape[0]
    init_guess = np.repeat(1/n, n)
    bounds = ((0.0, 1.0),) * n # an N-tuple of 2-tuples!
    # construct the constraints
    weights_sum_to_1 = {'type': 'eq',
                        'fun': lambda weights: np.sum(weights) - 1
    }
    def neg_sharpe(weights, riskfree_rate, er, cov):
        """
        Returns the negative of the sharpe ratio
        of the given portfolio
        """
        r = portfolio_return(weights, er)
        vol = portfolio_vol(weights, cov)
        return -(r - riskfree_rate)/vol
    
    weights = minimize(neg_sharpe, init_guess,
                       args=(riskfree_rate, er, cov), method='SLSQP',
                       options={'disp': False},
                       constraints=(weights_sum_to_1,),
                       bounds=bounds)
    return weights.x


def gmv(cov):
    """
    Returns the weights of the Global Minimum Volatility portfolio
    given a covariance matrix
    """
    n = cov.shape[0]
    return msr(0, np.repeat(1, n), cov)


def optimal_weights(n_points, er, cov):
    """
    Returns a list of weights that represent a grid of n_points on the efficient frontier
    """
    target_rs = np.linspace(er.min(), er.max(), n_points)
    weights = [minimize_vol(target_return, er, cov) for target_return in target_rs]
    return weights


def plot_ef(n_points, er, cov, style='.-', legend=False, show_cml=False, riskfree_rate=0, show_ew=False, show_gmv=False):
    """
    Plots the multi-asset efficient frontier
    """
    weights = optimal_weights(n_points, er, cov)
    rets = [portfolio_return(w, er) for w in weights]
    vols = [portfolio_vol(w, cov) for w in weights]
    ef = pd.DataFrame({
        "Returns": rets, 
        "Volatility": vols
    })
    ax = ef.plot.line(x="Volatility", y="Returns", style=style, legend=legend)
    if show_cml:
        ax.set_xlim(left = 0)
        # get MSR
        w_msr = msr(riskfree_rate, er, cov)
        r_msr = portfolio_return(w_msr, er)
        vol_msr = portfolio_vol(w_msr, cov)
        # add CML
        cml_x = [0, vol_msr]
        cml_y = [riskfree_rate, r_msr]
        ax.plot(cml_x, cml_y, color='green', marker='o', linestyle='dashed', linewidth=2, markersize=10)
    if show_ew:
        n = er.shape[0]
        w_ew = np.repeat(1/n, n)
        r_ew = portfolio_return(w_ew, er)
        vol_ew = portfolio_vol(w_ew, cov)
        # add EW
        ax.plot([vol_ew], [r_ew], color='goldenrod', marker='o', markersize=10)
    if show_gmv:
        w_gmv = gmv(cov)
        r_gmv = portfolio_return(w_gmv, er)
        vol_gmv = portfolio_vol(w_gmv, cov)
        # add EW
        ax.plot([vol_gmv], [r_gmv], color='midnightblue', marker='o', markersize=10)
        
        return ax

                         
def run_cppi(risky_r, safe_r=None, m=3, start=1000, floor=0.8, riskfree_rate=0.03, drawdown=None):
    """
    Run a backtest of the CPPI strategy, given a set of returns for the risky asset
    Returns a dictionary containing: Asset Value History, Risk Budget History, Risky Weight History
    """
    # set up the CPPI parameters
    dates = risky_r.index
    n_steps = len(dates)
    account_value = start
    floor_value = start*floor
    peak = account_value
    if isinstance(risky_r, pd.Series): 
        risky_r = pd.DataFrame(risky_r, columns=["R"])

    if safe_r is None:
        safe_r = pd.DataFrame().reindex_like(risky_r)
        safe_r.values[:] = riskfree_rate/12 # fast way to set all values to a number
    # set up some DataFrames for saving intermediate values
    account_history = pd.DataFrame().reindex_like(risky_r)
    risky_w_history = pd.DataFrame().reindex_like(risky_r)
    cushion_history = pd.DataFrame().reindex_like(risky_r)
    floorval_history = pd.DataFrame().reindex_like(risky_r)
    peak_history = pd.DataFrame().reindex_like(risky_r)

    for step in range(n_steps):
        if drawdown is not None:
            peak = np.maximum(peak, account_value)
            floor_value = peak*(1-drawdown)
        cushion = (account_value - floor_value)/account_value
        risky_w = m*cushion
        risky_w = np.minimum(risky_w, 1)
        risky_w = np.maximum(risky_w, 0)
        safe_w = 1-risky_w
        risky_alloc = account_value*risky_w
        safe_alloc = account_value*safe_w
        # recompute the new account value at the end of this step
        account_value = risky_alloc*(1+risky_r.iloc[step]) + safe_alloc*(1+safe_r.iloc[step])
        # save the histories for analysis and plotting
        cushion_history.iloc[step] = cushion
        risky_w_history.iloc[step] = risky_w
        account_history.iloc[step] = account_value
        floorval_history.iloc[step] = floor_value
        peak_history.iloc[step] = peak
    risky_wealth = start*(1+risky_r).cumprod()
    backtest_result = {
        "Wealth": account_history,
        "Risky Wealth": risky_wealth, 
        "Risk Budget": cushion_history,
        "Risky Allocation": risky_w_history,
        "m": m,
        "start": start,
        "floor": floor,
        "risky_r":risky_r,
        "safe_r": safe_r,
        "drawdown": drawdown,
        "peak": peak_history,
        "floor_h": floorval_history
    }
    return backtest_result


def summary_stats(r, riskfree_rate=0.05,freq="DAILY"):
    """
    Return a DataFrame that contains aggregated summary stats for the returns in the columns of r
    """
    #Dict for periods per year
    ppy = {
        "DAILY": 252,
        "WEEKLY": 52,
        "MONTHLY": 12
    }
    r = r.dropna()  
    ann_r = r.aggregate(annualize_rets, periods_per_year=ppy[freq])
    ann_vol = r.aggregate(annualize_vol, periods_per_year=ppy[freq])
    ann_sr = r.aggregate(sharpe_ratio, riskfree_rate=riskfree_rate, periods_per_year=ppy[freq])
    dd = r.aggregate(lambda r: drawdown(r).Drawdown.min())
    skew = r.aggregate(skewness)
    kurt = r.aggregate(kurtosis)
    gaussianVar=r.aggregate(var_gaussian,modified=False)
    cf_var5 = r.aggregate(var_gaussian, modified=True)
    hist_cvar5 = r.aggregate(cvar_historic)
    return pd.DataFrame({
        "Annualized Return": ann_r,
        "Annualized Vol": ann_vol,
        "Annualized Sharpe Ratio": ann_sr,
        "Skewness": skew,
        "Kurtosis": kurt,
        "Cornish-Fisher VaR (5%)": cf_var5,
        "Historic CVaR (5%)": hist_cvar5,
        "Gaussian VaR": gaussianVar,
        "Max Drawdown": dd
    })

                         
def gbm(n_years = 10, n_scenarios=1000, mu=0.07, sigma=0.15, steps_per_year=12, s_0=100.0, prices=True):
    """
    Evolution of Geometric Brownian Motion trajectories, such as for Stock Prices through Monte Carlo
    :param n_years:  The number of years to generate data for
    :param n_paths: The number of scenarios/trajectories
    :param mu: Annualized Drift, e.g. Market Return
    :param sigma: Annualized Volatility
    :param steps_per_year: granularity of the simulation
    :param s_0: initial value
    :return: a numpy array of n_paths columns and n_years*steps_per_year rows
    """
    # Derive per-step Model Parameters from User Specifications
    dt = 1/steps_per_year
    n_steps = int(n_years*steps_per_year) + 1
    # the standard way ...
    # rets_plus_1 = np.random.normal(loc=mu*dt+1, scale=sigma*np.sqrt(dt), size=(n_steps, n_scenarios))
    # without discretization error ...
    rets_plus_1 = np.random.normal(loc=(1+mu)**dt, scale=(sigma*np.sqrt(dt)), size=(n_steps, n_scenarios))
    rets_plus_1[0] = 1
    ret_val = s_0*pd.DataFrame(rets_plus_1).cumprod() if prices else rets_plus_1-1
    return ret_val

                         
import statsmodels.api as sm
from scipy.stats import norm
def regress(dependent_variable, explanatory_variables, alpha=True):
    """
    Runs a linear regression to decompose the dependent variable into the explanatory variables
    returns an object of type statsmodel's RegressionResults on which you can call
        .summary() to print a full summary
        .params for the coefficients
        .tvalues and .pvalues for the significance levels
        .rsquared_adj and .rsquared for quality of fit
    """
    if alpha:
        explanatory_variables = explanatory_variables.copy()
        explanatory_variables["Alpha"] = 1
    
    lm = sm.OLS(dependent_variable, explanatory_variables).fit()
    return lm

def portfolio_tracking_error(weights, ref_r, bb_r):
    """
    returns the tracking error between the reference returns
    and a portfolio of building block returns held with given weights
    """
    return tracking_error(ref_r, (weights*bb_r).sum(axis=1))

                         
def style_analysis(dependent_variable, explanatory_variables):
    """
    Returns the optimal weights that minimizes the Tracking error between
    a portfolio of the explanatory variables and the dependent variable
    """
    n = explanatory_variables.shape[1]
    init_guess = np.repeat(1/n, n)
    bounds = ((0.0, 1.0),) * n # an N-tuple of 2-tuples!
    # construct the constraints
    weights_sum_to_1 = {'type': 'eq',
                        'fun': lambda weights: np.sum(weights) - 1
    }
    solution = minimize(portfolio_tracking_error, init_guess,
                       args=(dependent_variable, explanatory_variables,), method='SLSQP',
                       options={'disp': False},
                       constraints=(weights_sum_to_1,),
                       bounds=bounds)
    weights = pd.Series(solution.x, index=explanatory_variables.columns)
    return weights


def ff_analysis(r, factors):
    """
    Returns the loadings  of r on the Fama French Factors
    which can be read in using get_fff_returns()
    the index of r must be a (not necessarily proper) subset of the index of factors
    r is either a Series or a DataFrame
    """
    if isinstance(r, pd.Series):
        dependent_variable = r
        explanatory_variables = factors.loc[r.index]
        tilts = regress(dependent_variable, explanatory_variables).params
    elif isinstance(r, pd.DataFrame):
        tilts = pd.DataFrame({col: ff_analysis(r[col], factors) for col in r.columns})
    else:
        raise TypeError("r must be a Series or a DataFrame")
    return tilts


def weight_ew(r, cap_weights=None, max_cw_mult=None, microcap_threshold=None, **kwargs):
    """
    Returns the weights of the EW portfolio based on the asset returns "r" as a DataFrame
    If supplied a set of capweights and a capweight tether, it is applied and reweighted 
    """
    n = len(r.columns)
    ew = pd.Series(1/n, index=r.columns)
    if cap_weights is not None:
        cw = cap_weights.loc[r.index[0]] # starting cap weight
        ## exclude microcaps
        if microcap_threshold is not None and microcap_threshold > 0:
            microcap = cw < microcap_threshold
            ew[microcap] = 0
            ew = ew/ew.sum()
        #limit weight to a multiple of capweight
        if max_cw_mult is not None and max_cw_mult > 0:
            ew = np.minimum(ew, cw*max_cw_mult)
            ew = ew/ew.sum() #reweight
    return ew


def weight_cw(r, cap_weights, **kwargs):
    """
    Returns the weights of the CW portfolio based on the time series of capweights
    """
    w = cap_weights.loc[r.index[1]]
    return w/w.sum()


def backtest_ws(r, estimation_window=60, weighting=weight_ew, verbose=False, **kwargs):
    """
    Backtests a given weighting scheme, given some parameters:
    r : asset returns to use to build the portfolio
    estimation_window: the window to use to estimate parameters
    weighting: the weighting scheme to use, must be a function that takes "r", and a variable number of keyword-value arguments
    """
    n_periods = r.shape[0]
    # return windows
    windows = [(start, start+estimation_window) for start in range(n_periods-estimation_window)]
    weights = [weighting(r.iloc[win[0]:win[1]], **kwargs) for win in windows]
    # convert List of weights to DataFrame
    weights = pd.DataFrame(weights, index=r.iloc[estimation_window:].index, columns=r.columns)
    returns = (weights * r).sum(axis="columns",  min_count=1) #mincount is to generate NAs if all inputs are NAs
    return returns


def sample_cov(r, **kwargs):
    """
    Returns the sample covariance of the supplied returns
    """
    return r.cov()


def weight_gmv(r, cov_estimator=sample_cov, **kwargs):
    """
    Produces the weights of the GMV portfolio given a covariance matrix of the returns 
    """
    est_cov = cov_estimator(r, **kwargs)
    return gmv(est_cov)


def cc_cov(r, **kwargs):
    """
    Estimates a covariance matrix by using the Elton/Gruber Constant Correlation model
    """
    rhos = r.corr()
    n = rhos.shape[0]
    # this is a symmetric matrix with diagonals all 1 - so the mean correlation is ...
    rho_bar = (rhos.values.sum()-n)/(n*(n-1))
    ccor = np.full_like(rhos, rho_bar)
    np.fill_diagonal(ccor, 1.)
    sd = r.std()
    return pd.DataFrame(ccor * np.outer(sd, sd), index=r.columns, columns=r.columns)


def shrinkage_cov(r, delta=0.5, **kwargs):
    """
    Covariance estimator that shrinks between the Sample Covariance and the Constant Correlation Estimators
    """
    prior = cc_cov(r, **kwargs)
    sample = sample_cov(r, **kwargs)
    return delta*prior + (1-delta)*sample


def risk_contribution(w,cov):
    """
    Compute the contributions to risk of the constituents of a portfolio, given a set of portfolio weights and a covariance matrix
    """
    total_portfolio_var = portfolio_vol(w,cov)**2
    # Marginal contribution of each constituent
    marginal_contrib = cov@w
    risk_contrib = np.multiply(marginal_contrib,w.T)/total_portfolio_var
    return risk_contrib


def target_risk_contributions(target_risk, cov):
    """
    Returns the weights of the portfolio that gives you the weights such
    that the contributions to portfolio risk are as close as possible to
    the target_risk, given the covariance matrix
    """
    n = cov.shape[0]
    init_guess = np.repeat(1/n, n)
    bounds = ((0.0, 1.0),) * n # an N-tuple of 2-tuples!
    # construct the constraints
    weights_sum_to_1 = {'type': 'eq',
                        'fun': lambda weights: np.sum(weights) - 1
    }
    def msd_risk(weights, target_risk, cov):
        """
        Returns the Mean Squared Difference in risk contributions
        between weights and target_risk
        """
        w_contribs = risk_contribution(weights, cov)
        return ((w_contribs-target_risk)**2).sum()
    
    weights = minimize(msd_risk, init_guess,
                       args=(target_risk, cov), method='SLSQP',
                       options={'disp': False},
                       constraints=(weights_sum_to_1,),
                       bounds=bounds)
    return weights.x


def equal_risk_contributions(cov):
    """
    Returns the weights of the portfolio that equalizes the contributions
    of the constituents based on the given covariance matrix
    """
    n = cov.shape[0]
    return target_risk_contributions(target_risk=np.repeat(1/n,n), cov=cov)


def weight_erc(r, cov_estimator=sample_cov, **kwargs):
    """
    Produces the weights of the ERC portfolio given a covariance matrix of the returns 
    """
    est_cov = cov_estimator(r, **kwargs)
    return equal_risk_contributions(est_cov)


def discount(t, r):
    """
    Compute the price of a pure discount bond that pays a dollar at time period t
    and r is the per-period interest rate
    returns a |t| x |r| Series or DataFrame
    r can be a float, Series or DataFrame
    returns a DataFrame indexed by t
    """
    discounts = pd.DataFrame([(r+1)**-i for i in t])
    discounts.index = t
    return discounts


def pv(flows, r):
    """
    Compute the present value of a sequence of cash flows given by the time (as an index) and amounts
    r can be a scalar, or a Series or DataFrame with the number of rows matching the num of rows in flows
    """
    dates = flows.index
    discounts = discount(dates, r)
    return discounts.multiply(flows, axis='rows').sum()


def funding_ratio(assets, liabilities, r):
    """
    Computes the funding ratio of a series of liabilities, based on an interest rate and current value of assets
    """
    return pv(assets, r)/pv(liabilities, r)


def inst_to_ann(r):
    """
    Convert an instantaneous interest rate to an annual interest rate
    """
    return np.expm1(r)


def ann_to_inst(r):
    """
    Convert an instantaneous interest rate to an annual interest rate
    """
    return np.log1p(r)


def cir(n_years = 10, n_scenarios=1, a=0.05, b=0.03, sigma=0.05, steps_per_year=12, r_0=None):
    """
    Generate random interest rate evolution over time using the CIR model
    b and r_0 are assumed to be the annualized rates, not the short rate
    and the returned values are the annualized rates as well
    """
    if r_0 is None: r_0 = b 
    r_0 = ann_to_inst(r_0)
    dt = 1/steps_per_year
    num_steps = int(n_years*steps_per_year) + 1 # because n_years might be a float
    
    shock = np.random.normal(0, scale=np.sqrt(dt), size=(num_steps, n_scenarios))
    rates = np.empty_like(shock)
    rates[0] = r_0

    ## For Price Generation
    h = math.sqrt(a**2 + 2*sigma**2)
    prices = np.empty_like(shock)
    ####

    def price(ttm, r):
        _A = ((2*h*math.exp((h+a)*ttm/2))/(2*h+(h+a)*(math.exp(h*ttm)-1)))**(2*a*b/sigma**2)
        _B = (2*(math.exp(h*ttm)-1))/(2*h + (h+a)*(math.exp(h*ttm)-1))
        _P = _A*np.exp(-_B*r)
        return _P
    prices[0] = price(n_years, r_0)
    ####
    
    for step in range(1, num_steps):
        r_t = rates[step-1]
        d_r_t = a*(b-r_t)*dt + sigma*np.sqrt(r_t)*shock[step]
        rates[step] = abs(r_t + d_r_t)
        # generate prices at time t as well ...
        prices[step] = price(n_years-step*dt, rates[step])

    rates = pd.DataFrame(data=inst_to_ann(rates), index=range(num_steps))
    ### for prices
    prices = pd.DataFrame(data=prices, index=range(num_steps))
    ###
    return rates, prices


def bond_cash_flows(maturity, principal=100, coupon_rate=0.03, coupons_per_year=12):
    """
    Returns the series of cash flows generated by a bond,
    indexed by the payment/coupon number
    """
    n_coupons = round(maturity*coupons_per_year)
    coupon_amt = principal*coupon_rate/coupons_per_year
    coupons = np.repeat(coupon_amt, n_coupons)
    coupon_times = np.arange(1, n_coupons+1)
    cash_flows = pd.Series(data=coupon_amt, index=coupon_times)
    cash_flows.iloc[-1] += principal
    return cash_flows
    

def bond_price(maturity, principal=100, coupon_rate=0.03, coupons_per_year=12, discount_rate=0.03):
    """
    Computes the price of a bond that pays regular coupons until maturity
    at which time the principal and the final coupon is returned
    This is not designed to be efficient, rather,
    it is to illustrate the underlying principle behind bond pricing!
    If discount_rate is a DataFrame, then this is assumed to be the rate on each coupon date
    and the bond value is computed over time.
    i.e. The index of the discount_rate DataFrame is assumed to be the coupon number
    """
    if isinstance(discount_rate, pd.DataFrame):
        pricing_dates = discount_rate.index
        prices = pd.DataFrame(index=pricing_dates, columns=discount_rate.columns)
        for t in pricing_dates:
            prices.loc[t] = bond_price(maturity-t/coupons_per_year, principal, coupon_rate, coupons_per_year,
                                      discount_rate.loc[t])
        return prices
    else: # base case ... single time period
        if maturity <= 0: return principal+principal*coupon_rate/coupons_per_year
        cash_flows = bond_cash_flows(maturity, principal, coupon_rate, coupons_per_year)
        return pv(cash_flows, discount_rate/coupons_per_year)


def macaulay_duration(flows, discount_rate):
    """
    Computes the Macaulay Duration of a sequence of cash flows, given a per-period discount rate
    """
    discounted_flows = discount(flows.index, discount_rate)*pd.DataFrame(flows)
    weights = discounted_flows/discounted_flows.sum()
    return np.average(flows.index, weights=weights.iloc[:,0])


def match_durations(cf_t, cf_s, cf_l, discount_rate):
    """
    Returns the weight W in cf_s that, along with (1-W) in cf_l will have an effective
    duration that matches cf_t
    """
    d_t = macaulay_duration(cf_t, discount_rate)
    d_s = macaulay_duration(cf_s, discount_rate)
    d_l = macaulay_duration(cf_l, discount_rate)
    return (d_l - d_t)/(d_l - d_s)


def bond_total_return(monthly_prices, principal, coupon_rate, coupons_per_year):
    """
    Computes the total return of a Bond based on monthly bond prices and coupon payments
    Assumes that dividends (coupons) are paid out at the end of the period (e.g. end of 3 months for quarterly div)
    and that dividends are reinvested in the bond
    """
    coupons = pd.DataFrame(data = 0, index=monthly_prices.index, columns=monthly_prices.columns)
    t_max = monthly_prices.index.max()
    pay_date = np.linspace(12/coupons_per_year, t_max, int(coupons_per_year*t_max/12), dtype=int)
    coupons.iloc[pay_date] = principal*coupon_rate/coupons_per_year
    total_returns = (monthly_prices + coupons)/monthly_prices.shift()-1
    return total_returns.dropna()

def bt_mix(r1, r2, allocator, **kwargs):
    """
    Runs a back test (simulation) of allocating between a two sets of returns
    r1 and r2 are T x N DataFrames or returns where T is the time step index and N is the number of scenarios.
    allocator is a function that takes two sets of returns and allocator specific parameters, and produces
    an allocation to the first portfolio (the rest of the money is invested in the GHP) as a T x 1 DataFrame
    Returns a T x N DataFrame of the resulting N portfolio scenarios
    """
    if not r1.shape == r2.shape:
        raise ValueError("r1 and r2 should have the same shape")
    weights = allocator(r1, r2, **kwargs)
    if not weights.shape == r1.shape:
        raise ValueError("Allocator returned weights with a different shape than the returns")
    r_mix = weights*r1 + (1-weights)*r2
    return r_mix

def fixedmix_allocator(r1, r2, w1, **kwargs):
    """
    Produces a time series over T steps of allocations between the PSP and GHP across N scenarios
    PSP and GHP are T x N DataFrames that represent the returns of the PSP and GHP such that:
     each column is a scenario
     each row is the price for a timestep
    Returns an T x N DataFrame of PSP Weights
    """
    return pd.DataFrame(data = w1, index=r1.index, columns=r1.columns)

def terminal_values(rets):
    """
    Computes the terminal values from a set of returns supplied as a T x N DataFrame
    Return a Series of length N indexed by the columns of rets
    """
    return (rets+1).prod()

def terminal_stats(rets, floor = 0.8, cap=np.inf, name="Stats"):
    """
    Produce Summary Statistics on the terminal values per invested dollar
    across a range of N scenarios
    rets is a T x N DataFrame of returns, where T is the time-step (we assume rets is sorted by time)
    Returns a 1 column DataFrame of Summary Stats indexed by the stat name 
    """
    terminal_wealth = (rets+1).prod()
    breach = terminal_wealth < floor
    reach = terminal_wealth >= cap
    p_breach = breach.mean() if breach.sum() > 0 else np.nan
    p_reach = reach.mean() if reach.sum() > 0 else np.nan
    e_short = (floor-terminal_wealth[breach]).mean() if breach.sum() > 0 else np.nan
    e_surplus = (-cap+terminal_wealth[reach]).mean() if reach.sum() > 0 else np.nan
    sum_stats = pd.DataFrame.from_dict({
        "mean": terminal_wealth.mean(),
        "std" : terminal_wealth.std(),
        "p_breach": p_breach,
        "e_short":e_short,
        "p_reach": p_reach,
        "e_surplus": e_surplus
    }, orient="index", columns=[name])
    return sum_stats

def glidepath_allocator(r1, r2, start_glide=1, end_glide=0.0):
    """
    Allocates weights to r1 starting at start_glide and ends at end_glide
    by gradually moving from start_glide to end_glide over time
    """
    n_points = r1.shape[0]
    n_col = r1.shape[1]
    path = pd.Series(data=np.linspace(start_glide, end_glide, num=n_points))
    paths = pd.concat([path]*n_col, axis=1)
    paths.index = r1.index
    paths.columns = r1.columns
    return paths

def floor_allocator(psp_r, ghp_r, floor, zc_prices, m=3):
    """
    Allocate between PSP and GHP with the goal to provide exposure to the upside
    of the PSP without going violating the floor.
    Uses a CPPI-style dynamic risk budgeting algorithm by investing a multiple
    of the cushion in the PSP
    Returns a DataFrame with the same shape as the psp/ghp representing the weights in the PSP
    """
    if zc_prices.shape != psp_r.shape:
        raise ValueError("PSP and ZC Prices must have the same shape")
    n_steps, n_scenarios = psp_r.shape
    account_value = np.repeat(1, n_scenarios)
    floor_value = np.repeat(1, n_scenarios)
    w_history = pd.DataFrame(index=psp_r.index, columns=psp_r.columns)
    for step in range(n_steps):
        floor_value = floor*zc_prices.iloc[step] ## PV of Floor assuming today's rates and flat YC
        cushion = (account_value - floor_value)/account_value
        psp_w = (m*cushion).clip(0, 1) # same as applying min and max
        ghp_w = 1-psp_w
        psp_alloc = account_value*psp_w
        ghp_alloc = account_value*ghp_w
        # recompute the new account value at the end of this step
        account_value = psp_alloc*(1+psp_r.iloc[step]) + ghp_alloc*(1+ghp_r.iloc[step])
        w_history.iloc[step] = psp_w
    return w_history

def drawdown_allocator(psp_r, ghp_r, maxdd, m=3):
    """
    Allocate between PSP and GHP with the goal to provide exposure to the upside
    of the PSP without going violating the floor.
    Uses a CPPI-style dynamic risk budgeting algorithm by investing a multiple
    of the cushion in the PSP
    Returns a DataFrame with the same shape as the psp/ghp representing the weights in the PSP
    """
    n_steps, n_scenarios = psp_r.shape
    account_value = np.repeat(1, n_scenarios)
    floor_value = np.repeat(1, n_scenarios)
    peak_value = np.repeat(1, n_scenarios)
    w_history = pd.DataFrame(index=psp_r.index, columns=psp_r.columns)
    for step in range(n_steps):
        floor_value = (1-maxdd)*peak_value ### Floor is based on Prev Peak
        cushion = (account_value - floor_value)/account_value
        psp_w = (m*cushion).clip(0, 1) # same as applying min and max
        ghp_w = 1-psp_w
        psp_alloc = account_value*psp_w
        ghp_alloc = account_value*ghp_w
        # recompute the new account value and prev peak at the end of this step
        account_value = psp_alloc*(1+psp_r.iloc[step]) + ghp_alloc*(1+ghp_r.iloc[step])
        peak_value = np.maximum(peak_value, account_value)
        w_history.iloc[step] = psp_w
    return w_history

import statsmodels.api as sm
def regress(dependent_variable, explanatory_variables, alpha=True):
    """
    Runs a linear regression to decompose the dependent variable into the explanatory variables
    returns an object of type statsmodel's RegressionResults on which you can call
       .summary() to print a full summary
       .params for the coefficients
       .tvalues and .pvalues for the significance levels
       .rsquared_adj and .rsquared for quality of fit
    """
    if alpha:
        explanatory_variables = explanatory_variables.copy()
        explanatory_variables["Alpha"] = 1
    
    lm = sm.OLS(dependent_variable, explanatory_variables).fit()
    return lm

def money_format(value):
    """
    Returns the value in monetary value

    Parameters
    ----------
    value : float
        Value to be formatted for printing.

    Returns
    -------
    money : TYPE
        DESCRIPTION.

    """
    value = str(value).split('.')
    money = ''
    count = 1

    for digit in value[0][::-1]:
        if count != 3:
            money += digit
            count += 1
        else:
            money += f'{digit}'
            count = 1

    if len(value) == 1:
        money = ('$' + money[::-1]).replace('$-','-$')
    else:
        money = ('$' + money[::-1] + '.' + value[1]).replace('$-','-$')

    return money

#%% Options

def bs_option_price(spot,strike,rf,vol,side='c',T=1):
    """
    Calculate the Black-Scholes option price for European options.
    
    Parameters:
    spot (float): Current price of the underlying asset.
    strike (float): Strike price of the option.
    rf (float): Risk-free interest rate (annualized).
    vol (float): Volatility of the underlying asset (annualized).
    side (str): 'call' for call option, 'put' for put option.
    T (float): Time to expiration in years (default is 1 year).
    
    Returns:
    float: The calculated option price.
    """
    d1 = (np.log(spot / strike) + (rf + 0.5 * vol ** 2) * T) / (vol * np.sqrt(T))
    d2 = d1 - vol * np.sqrt(T)
    
    if side == 'c':
        price = (spot * norm.cdf(d1) - strike * np.exp(-rf * T) * norm.cdf(d2))
    elif side == 'p':
        price = (strike * np.exp(-rf * T) * norm.cdf(-d2) - spot * norm.cdf(-d1))
    else:
        raise ValueError("side must be either 'c' or 'p'")
    
    return price

def implied_volatility(option_price, spot, strike, rf, side='c', T=1):
    """
    Calculate the implied volatility of an option using the Black-Scholes model.
    
    Parameters:
    option_price (float): Market price of the option.
    spot (float): Current price of the underlying asset.
    strike (float): Strike price of the option.
    rf (float): Risk-free interest rate (annualized).
    side (str): 'call' for call option, 'put' for put option.
    T (float): Time to expiration in years (default is 1 year).
    
    Returns:
    float: The implied volatility.
    """
    from scipy.optimize import brentq
    
    def objective_function(vol):
        return bs_option_price(spot, strike, rf, vol, side, T) - option_price
    
    # Use Brent's method to find the root
    try:
        iv = brentq(objective_function, 1e-6, 5.0)
        return iv
    except ValueError:
        return np.nan  # Return NaN if no solution is found

def bs_delta(spot, strike, rf, vol, side='c', T=1):
    """
    Calculate the Delta of a European option using the Black-Scholes model.
    
    Parameters:
    spot (float): Current price of the underlying asset.
    strike (float): Strike price of the option.
    rf (float): Risk-free interest rate (annualized).
    vol (float): Volatility of the underlying asset (annualized).
    side (str): 'call' for call option, 'put' for put option.
    T (float): Time to expiration in years (default is 1 year).
    
    Returns:
    float: The Delta of the option.
    """
    d1 = (np.log(spot / strike) + (rf + 0.5 * vol ** 2) * T) / (vol * np.sqrt(T))
    
    if side == 'c':
        delta = norm.cdf(d1)
    elif side == 'p':
        delta = norm.cdf(d1) - 1
    else:
        raise ValueError("side must be either 'c' or 'p'")
    
    return delta

def bs_gamma(spot, strike, rf, vol, side='c', T=1):
    """
    Calculate the Gamma of a European option using the Black-Scholes model.
    
    Parameters:
    spot (float): Current price of the underlying asset.
    strike (float): Strike price of the option.
    rf (float): Risk-free interest rate (annualized).
    vol (float): Volatility of the underlying asset (annualized).
    side (str): 'call' for call option, 'put' for put option.
    T (float): Time to expiration in years (default is 1 year).
    
    Returns:
    float: The Gamma of the option.
    """
    d1 = (np.log(spot / strike) + (rf + 0.5 * vol ** 2) * T) / (vol * np.sqrt(T))
    
    gamma = norm.pdf(d1) / (spot * vol * np.sqrt(T))
    
    return gamma

def bs_vega(spot, strike, rf, vol, side='c', T=1):
    """
    Calculate the Vega of a European option using the Black-Scholes model.
    
    Parameters:
    spot (float): Current price of the underlying asset.
    strike (float): Strike price of the option.
    rf (float): Risk-free interest rate (annualized).
    vol (float): Volatility of the underlying asset (annualized).
    side (str): 'call' for call option, 'put' for put option.
    T (float): Time to expiration in years (default is 1 year).
    
    Returns:
    float: The Vega of the option.
    """
    d1 = (np.log(spot / strike) + (rf + 0.5 * vol ** 2) * T) / (vol * np.sqrt(T))
    
    vega = spot * norm.pdf(d1) * np.sqrt(T)
    
    return vega

def bs_theta(spot, strike, rf, vol, side='c', T=1):
    """
    Calculate the Theta of a European option using the Black-Scholes model.
    
    Parameters:
    spot (float): Current price of the underlying asset.
    strike (float): Strike price of the option.
    rf (float): Risk-free interest rate (annualized).
    vol (float): Volatility of the underlying asset (annualized).
    side (str): 'call' for call option, 'put' for put option.
    T (float): Time to expiration in years (default is 1 year).
    
    Returns:
    float: The Theta of the option.
    """
    d1 = (np.log(spot / strike) + (rf + 0.5 * vol ** 2) * T) / (vol * np.sqrt(T))
    d2 = d1 - vol * np.sqrt(T)
    
    if side == 'c':
        theta = (-spot * norm.pdf(d1) * vol / (2 * np.sqrt(T)) - rf * strike * np.exp(-rf * T) * norm.cdf(d2))
    elif side == 'p':
        theta = (-spot * norm.pdf(d1) * vol / (2 * np.sqrt(T)) + rf * strike * np.exp(-rf * T) * norm.cdf(-d2))
    else:
        raise ValueError("side must be either 'c' or 'p'")
    
    return theta


# Rho
def bs_rho(spot, strike, rf, vol, side='c', T=1):
    """
    Calculate the Rho of a European option using the Black-Scholes model.
    
    Parameters:
    spot (float): Current price of the underlying asset.
    strike (float): Strike price of the option.
    rf (float): Risk-free interest rate (annualized).
    vol (float): Volatility of the underlying asset (annualized).
    side (str): 'call' for call option, 'put' for put option.
    T (float): Time to expiration in years (default is 1 year).
    
    Returns:
    float: The Rho of the option.
    """
    d2 = (np.log(spot / strike) + (rf - 0.5 * vol ** 2) * T) / (vol * np.sqrt(T))
    
    if side == 'c':
        rho = strike * T * np.exp(-rf * T) * norm.cdf(d2)
    elif side == 'p':
        rho = -strike * T * np.exp(-rf * T) * norm.cdf(-d2)
    else:
        raise ValueError("side must be either 'c' or 'p'")
    
    return rho

def bs_summary_greeks(spot, strike, rf, vol, side='c', T=1):
    """
    Calculate the summary of Greeks for a European option using the Black-Scholes model.
    
    Parameters:
    spot (float): Current price of the underlying asset.
    strike (float): Strike price of the option.
    rf (float): Risk-free interest rate (annualized).
    vol (float): Volatility of the underlying asset (annualized).
    side (str): 'call' for call option, 'put' for put option.
    T (float): Time to expiration in years (default is 1 year).
    
    Returns:
    pd.DataFrame: A pandas DataFrame containing Delta, Gamma, Vega, Theta, and Rho as column and the 
    calculation parameters as columns.
    """
    row_name = str(f"S0: {spot}, K: {strike}, rf: {rf}, IV: {vol}, Side: {side}, T: {T}")
    greeks = {
        'Delta': bs_delta(spot, strike, rf, vol, side, T),
        'Gamma': bs_gamma(spot, strike, rf, vol, side, T),
        'Vega': bs_vega(spot, strike, rf, vol, side, T),
        'Theta': bs_theta(spot, strike, rf, vol, side, T),
        'Rho': bs_rho(spot, strike, rf, vol, side, T)
    }
    
    return pd.DataFrame(greeks, index=[0])

class Option(object):
    """Option class to represent a financial option with its parameters and methods for pricing and Greeks 
    calculation. Subclasses can be of CallOption or PutOption, which inherit from this base class.
    Attributes:
        spot (float): Current price of the underlying asset.
        strike (float): Strike price of the option.
        rf (float): Risk-free interest rate (annualized).
        vol (float): Volatility of the underlying asset (annualized).
        side (str): 'call' for call option, 'put' for put option.
        expiry (str): YYYMM as expiration date. 
        underlying (str): The underlying asset for the option.
        
    """
    def __init__(self,underlying ,spot, strike, rf, vol, side='c', exercise = 'e',expiry :str = '202506'):
        """
        Initialize the Option object with parameters.
        
        Parameters:
        spot (float): Current price of the underlying asset.
        strike (float): Strike price of the option.
        rf (float): Risk-free interest rate (annualized).
        vol (float): Volatility of the underlying asset (annualized).
        side (str): 'c' for call option, 'p' for put option.
        exercise (str): Type of option exercise ('e' for 'european' or 'a' for 'american, default is 'e').
        T (float): Time to expiration in years (default is 1 year).
        """
        self.underlying = underlying
        self.spot = spot
        self.strike = strike
        self.rf = rf
        self.vol = vol
        self.side = side
        self.T = (datetime.datetime.strptime(expiry, '%Y%m').date() - datetime.datetime.now().date()).days/365
        #self.T = self.T.days / 365.0
        self.exercise = exercise  # Default type is European option
        self.expiry = expiry
        self.exchange = 'SMART'  # Default exchange is SMART
        
    def price(self):
        """
        Calculate the option price using the Black-Scholes model.
        
        Returns:
        float: The calculated option price.
        """
        return bs_option_price(self.spot, self.strike, self.rf, self.vol, self.side, self.T)
    
    def greeks(self):
        """Calculates greeks and returns a Dataframe with the results.
        Returns: a DataFrame with the greeks Delta, Gamma, Vega, Theta, and Rho.
        """
        return bs_summary_greeks(self.spot, self.strike, self.rf, self.vol, self.side, self.T)
    
    def option_pnl(self, price_change):
        """
        Calculate the profit and loss (PnL) of the option based on a change in the underlying asset's price.
        
        Parameters:
        price_change (float): Change in the price of the underlying asset.
        
        Returns:
        float: The PnL of the option.
        """
        new_spot = self.spot + price_change
        return self.price() - bs_option_price(new_spot, self.strike, self.rf, self.vol, self.side, self.T)



#%% Physical Ops
def swap_m2m(preciosFija,preciosFlotante,strike,nocional,nDias):
    """
    Función que valora a mercado un asset swap. 

    Parameters
    ----------
    preciosFija : pandas.DataFrame()
        DataFrame que contiene los precios del activo de la pata fija.
    preciosFlotante : pandas.DataFrame()
        DataFrame que contiene los precios del activo de la pata fija.
    strike : float
        Spread por encima/debajo de la pata flotante.
    nDias: int
        Indica el número de días de la ventana de retrospección 
            
    nocional : int
        Valor nocional del contrato .

    Returns
    -------
    float.
        Valor del spread actual a favor o en contra por contrato

    """
    fija=preciosFija[-nDias:].mean()
    flotante=preciosFlotante[-nDias:].mean()+strike
    m2m=(flotante-fija)*nocional
    return m2m

#resultado=swap_m2m(precios['CL1 Comdty'][-60:],precios['CO1 Comdty'][-60:],-4.59,1000000,10)

def freightConverter(vessel,lumpSum):
    """
    Conversion of Lump Sum cost to USD / Metric Tonne
    ----------
    vessel : str
        Vessel type of the freight.
    lumpSum : float
        Freight cost in USD.

    Returns
    -------
    None.

    """
    buques={'VLCC':230000,
            'Aframax': 100000,
            'Suezmax':130000,
            'Panamax':50000,
            'Handymax':38000}
    return lumpSum/buques[vessel]

def showPaths(source,hedge):
    """
    Concatenates historical behavior of two time series, the first one labeled as source
    is the source of the risk and the second shows a potential hedge.

    type pandas.Series() or pandas.DataFrame
    ----------
    data1 : pandas.Series()
        Pandas time series of the source of the risk (product or freight route).
    data2 : pandas.Series()
        Pandas time series of a potential financial hedge.

    Returns
    -------
    pandas.DataFrame() of prices and returns. 

    """
    prices=pd.DataFrame()
    prices['source']=source.dropna()
    prices['hedge']=hedge.dropna()
    prices.dropna(axis=0)
    returns=prices.pct_change()
    return prices,returns
            
def historic_cfar_ffa(historic_prices,loadSize:int,hedgeRatio:float,vessel:str,horizon:int,confidence:float):
    """
    Calculates historic Cash Flow at Risk (CFaR) for an imperfect freight 
    hedge.

    Parameters
    ----------
    histPrices : pandas.DataFrame
        Historical Price Series of the source and the hedge.
    loadSize : int
        Load Size in Metric Tonnes.
    hedgeRatio: float
        Fraction to Hedge to fit regression analysis.
    vessel : str
        Type of Vessel to hire. Available fields are
            'VLCC':230000,
            'Aframax': 100000,
            'Suezmax':130000,
            'Panamax':50000,
            'Handymax':38000.
    horizon : int
        Days of open exposure of the FFA.
    confidence : float
        Statistical confidence level of the analysis.

    Returns
    -------
    float.
        The Cash Flow at Risk 

    """
    vesselLoads={'VLCC':230000,
            'Aframax': 70000, # Ojo aquí son 70 o 100?
            'Suezmax':130000,
            'Panamax':50000,
            'Handymax':38000,
                'MR':38000}
    p=historic_prices.dropna()
    r=p.pct_change().dropna() # Daily returns
    z=r.quantile(confidence)
    usdMt=p[-1:]/vesselLoads[vessel] # Price to quantify exposure
    exposure=usdMt['source']*loadSize # Exposure at current prices
    notional=usdMt['hedge']*loadSize*hedgeRatio
    # limit variation at confidence level
    ind=exposure*z['source']*np.sqrt(horizon) # potential variation in cargo $
    hdg=notional*z['hedge']*np.sqrt(horizon) # potential variation in FFA $
    cfar=ind-hdg # Cash Flow at Risk
    return float(cfar) # Cash Flow at Risk in $ 
   
def ws2usdmt(route,ws_quote:float):
    """
    Converts WorldScale quotes into USD/MT depending on the route for the year

    Parameters
    ----------
    route : str
        Route Code as per the CME / Baltic index.
    quote : float
        Quote in World Scale factor

    Returns
    -------
    float.

    """
    routes={'LPG':12,
            'TD26':20,
            'TD20':19.09,
            'TD25':23.17,
            'TC14':24.17}
    usdMt=ws_quote*0.01*routes[route]
    return usdMt
import seaborn as sns
def cfarFfa(histPrices,loadSize:int,hedgeRatio:float,nSims:int,vessel:str,horizon:int,confidence:float,graph=False,lumpSum=False):
    """
    Calcula el Cash Flow @ Risk CFaR para una serie de precios de 
    fletes (lumpSum)

    Parameters
    ----------
    histPrices : pandas.DataFrame
        Precios históricos en Lump Sum.
    side : int
        lado de la operación : 1 = Buy , -1 = Sell
    p_0 : float
        Precio strike del swap a simular (determinante de pago o cobro)
    window : int
        Ventana para retroliquidación de las patas (periodo del pricing)
    loadSize : int
        Toneladas Métricas a cubrir.
    hedgeRatio : float
        Razón de cobertura para error estacionario.
    nSims : int
        Número de simulaciones.
    vessel : str
        Tipo de Buque {'VLCC':230000,
            'Aframax': 100000, 
            'Suezmax':130000,
            'Panamax':50000,
            'Handymax':38000,
                'MR':38000} .
    horizon : int
        Plazo del riesgo en días.
    confidence : float
        Nivel de confianza estadístico del análisis.
    graph : Bool, optional
        Generar histograma. The default is False.
    lumpSum : Boolean, optional
        Entregar el valor del CFaR en lump sum. The default is False.

    Returns
    -------
    Gráfico y float
        histograma de frecuencia con el valor del CFaR.

    """
    r=histPrices.dropna().pct_change()           
    r.dropna(inplace=True)
    means=r.mean().values
    sds=r.std().values
    sd=np.diag(sds)
    rho=r.corr().values
    no_cols=len(r.columns.to_list())
    no_obs=horizon
    no_sim=nSims
    cor_matrix = rho                                          # The correlation matrix [no_cols x no_cols]
    cov_matrix = np.dot(sd, np.dot(cor_matrix, sd))           # The covariance matrix
    Chol = np.linalg.cholesky(cov_matrix)                     # Cholesky decomposition
    cf=pd.DataFrame(np.zeros(no_sim),columns=['source-hedge'])
    vesselLoads={'VLCC':230000,
            'Aframax': 70000, 
            'Suezmax':130000,
            'Panamax':50000,
            'Handymax':38000,
                'MR':38000}
    usdMt=histPrices[-1:]/vesselLoads[vessel] # Price to quantify exposure in $ x MT
    exposure=usdMt['source'][-1]*loadSize # Exposure at current prices
    notional=usdMt['hedge'][-1]*hedgeRatio*loadSize # Notional exposure through FFA    
    while no_sim>0: # Starts N simulations
        observations = np.random.normal(0,1,(no_cols,no_obs)) # Rd draws N(0,1) in [no_cols x no_obs]
        sam_eq_mean = Chol .dot(observations)               # Generating random MVN (0, cov_matrix)
        spm = sam_eq_mean.transpose() + means               # Adding the means column wise
        samples = spm.transpose()                           # Transposing back
        df=pd.DataFrame(samples.transpose(),columns=['source','hedge']) #to a DataFrame
        pDf=np.cumprod(1+df)                          # Turn to prices in USD x MT
        ruta =pDf['source'].iloc[horizon-1]*exposure       # Terminal value of the source+
        ffa = pDf['hedge'].iloc[horizon-1]*notional    # Pago si el promedio está por debajo
        # Stores terminal Cash Flow in DF
        cf['source-hedge'].iloc[nSims-no_sim]=ruta-ffa
        #print('terminado sim no :'+str(no_sim))
        no_sim=no_sim-1                                           # one less sim to run
    #Calculates the terminal payouts
    if lumpSum is True:
        cfar=float(cf.quantile(confidence).values)
        if graph is False: 
            return cfar   
        else:
            plt.figure(figsize=(6,7))
            if lumpSum is True:
                sns.distplot(cf, color="red", label="Cash Flow @ Risk "+money_format(round(cfar,2)), bins=50)
                plt.axvline(float(cf.quantile(confidence)), ls="--", color="red")
                plt.axvline(float(cf.quantile(1-confidence)), ls="--", color="red")
    else:
        cfar=float(cf.quantile(confidence).values)/loadSize
        sns.distplot(cf, color="red", label="Cash Flow @ Risk "+money_format(round(cfar,2)), bins=50)
        plt.axvline(float(cf.quantile(confidence)), ls="--", color="red")
        plt.axvline(float(cf.quantile(1-confidence)), ls="--", color="red")
    plt.legend()
    return money_format(round(float(cf.quantile(confidence).values),2))

#loadSize=70000
#z=0.95
#s_CFaR=montecarloCfar(prices,loadSize,hedgeRatio,nSims=1000,vessel='Aframax',horizon=30,confidence=z,graph=True,prices=False)                 
    
def cfarSwap(histPrices,strike:float,hedgeRatio:float,nSims:int,horizon:int,confidence:float,window=22,timeSpread=True,daysGap=20,graph=False):
    """
    Calcula el CashFlow@Risk de una swap de Indice (ej: WTI vs Brent) para
    un nivel de confianza estadística y horizonte de tiempo mediante simulacion
    correlacionada de montecarlo (Cholesky).El restultado se entrega en 
    la magnitud de las series de precio (USD/barril)

    Parameters
    ----------
    histPrices : Serie de Precios con la posición larga (col1)  y corta (Col2)
        pandas.DataFrame().
    strike: float
        Margen fijado del swap en términos de 
    hedgeRatio : float
        Razón de Cobertura aplicable .
    nSims : int
        Cantidad de simulaciones a ejecutar.
    horizon : int
        Longitud de las sendas de riesgo a simular.
    confidence : float
        Nivel de confianza estadístico del análisis.
    timeSpread : Bool, optional default is False
        Si es Timespread genera liquidación para promedios de meses diferentes
    daysGap : int
        número de días entre fechas de liquidación de promedios (ej m2-m1=22 por default)
    graph : TYPE, optional
        Muestr histograma del P&L terminal. The default is False.
    windows : tuple of int, optional
        Ventana de retrospección para liquidación del Pnl. Default=20 (1 mes).

    Returns
    -------
    float
    Cashflow at risk en las magnitudes de los insumos (USD/Bl).

    """
    r=histPrices.dropna().pct_change()           
    r.dropna(inplace=True)
    means=r.mean().values
    sds=r.std().values
    sd=np.diag(sds)
    rho=r.corr().values
    no_cols=len(r.columns.to_list())
    no_obs=horizon
    no_sim=nSims
    cor_matrix = rho                                          # The correlation matrix [no_cols x no_cols]
    cov_matrix = np.dot(sd, np.dot(cor_matrix, sd))           # The covariance matrix
    Chol = np.linalg.cholesky(cov_matrix)                     # Cholesky decomposition
    cf=pd.DataFrame(np.zeros(no_sim),columns=['source-hedge'])
    
    while no_sim>0: # Starts N simulations
        observations = np.random.normal(0,1,(no_cols,no_obs)) # Rd draws N(0,1) in [no_cols x no_obs]
        sam_eq_mean = Chol .dot(observations)               # Generating random MVN (0, cov_matrix)
        spm = sam_eq_mean.transpose() + means               # Adding the means column wise
        samples = spm.transpose()                           # Transposing back
        df=pd.DataFrame(samples.transpose(),columns=['source','hedge']) #to a DataFrame
        pDf=np.cumprod(1+df).rolling(window).mean() #El derivado liquida con promedio de window  # Multiplicar por los precios
        pDf=pDf*histPrices.dropna()[-1:].values #Convierte el indice 1 en magnitud original (precios)
        #Valor del spread (s) promedio a-b el dia de liquidación T
        if timeSpread is False:
            s_T=pDf['source'].iloc[horizon-1]-(pDf['hedge'].iloc[horizon-1]*hedgeRatio)-strike       
            # Stores terminal Cash Flow in DF
            cf['source-hedge'].iloc[nSims-no_sim]=s_T# Pago si s_T+k<0
            #print('terminado sim no :'+str(no_sim))
        else: # Si es timeSpread , tome mes previo... ( solo para timespreads de 1 mes)
            s_T=pDf['source'].shift(daysGap)-(pDf['hedge'].iloc[horizon-1]*hedgeRatio)-strike  
            # Stores terminal Cash Flow in DF
            cf['source-hedge'].iloc[nSims-no_sim]=s_T.iloc[-1]# Pago si s_T+k<0
            #print('terminado sim no :'+str(no_sim))
        
        no_sim=no_sim-1                                     # one less sim to run
    #Calcula el valor del quintil de riesgo (el 5% de casos negativos)    
    cfar=float(cf.quantile(1-confidence).values)
    if graph is False: 
        cfar # SOLO Entrega el resultado numérico   
    else: # Entrega el gráfico del histograma
        plt.figure(figsize=(6,7)) # Lienzo creado 
        sns.distplot(cf, color="red", label="Cash Flow @ Risk "+money_format(round(cfar,2))+'/Bl', bins=20)
        plt.axvline(float(cf.quantile(1-confidence)), ls="--", color="red")
        plt.legend()
    return cfar  

def cfarmc(side,p,volume,nSims,n_years,steps_per_year,lookBack,confidence,prices,p_0, y_max=120):
    """
    Calcula el Cashflow at risk de un commodity swap para un periodo de tiempo
    usando simulacón montecarlo de un Movimiento Browniando Geométrico 

    Parameters
    ----------
    side : int
        Lado de la operación. Buy =1 , Sell = -1.
    p : pd.DataFrame()
        Serie histórcia de precios .
    volume : int
        Volúmen a cubrir.
    nSims : int
        Número de escenarios a simular.
    n_years : float
        Fracción de año a simular.
    steps_per_year : int
        Número de cambios a simular por año.
    lookBack : int
        Número de periodos a usar en la retro-liquidación.
    confidence : float
        Nivel de confianza estadístico del análisis.
    prices : Boolean
        Si True, devuelve el segmento de precios usados para liquidación.
    p_0 : Float
        Precio fijo en el swap.
        
    y_max : int, optional
        Controla los ejes del gráfico como proporción del 
        máximo valor simulado. The default is 120.

    Returns
    -------
    cfar  al nivel de confianza requerido como int
    o dict{} que contiene el cfar y la matriz con los
    precios usados para la liquidación.

    """
    dt=1/steps_per_year                                       
    r=p.dropna().pct_change()
    r.replace([np.inf, -np.inf], np.nan, inplace=True)                  # Convierte en retornos       
    r.dropna(inplace=True)                          # Elimina no disponibles
    mu=r.mean()*252            # Anualiza los retornos
    sigma=annualize_vol(r, 252)                     # Anualiza la volatilidad
    no_sim=nSims                                    # Número de simulaciones 
    p_simulado=gbm(n_years=n_years,n_scenarios=nSims,mu=mu,sigma=sigma,steps_per_year=steps_per_year,s_0=p_0)
    if side>0:                                      # Paga si S_t < K
        tValues=-(p_0-(p_simulado[-lookBack:].mean()))  # Liquidación
        y_max=(tValues.values.max()*y_max/100)
    else:                                          # Paga si S_t > K
        tValues=(p_0-(p_simulado[-lookBack:].mean()))  # Liquidación
        y_max=(tValues.values.max()*y_max/100)
    
    cfarPgp=tValues.quantile(1-confidence)         # Percentil relevante
    
    if prices is True:
        return {'CF@R':cfarPgp*volume,
                'p_liquidacion':p_simulado[-lookBack:]}
    else:
        return cfarPgp*volume
        
#cfarmc(1,prices['hedge'],1,100000,16/365,365,10,0.025,False,45, y_max=120)
        
def getBloombergPrices(filename:str):
    """
    Importa las series de precios de bloomberg de un archivo sin espacios
    como un Dataframe

    Parameters
    ----------
    filename : file
        Archivo de excel que contiene la información a importar.

    Returns
    -------
    pandas.DataFrame().

    """
    rawData=pd.read_excel(filename)
    
    return rawData

def preciosBlp(lista_nemos,frecuencia, campo, inicio, fin = dt.datetime.now()):
        
        inicio = dt.datetime.strptime(inicio, '%Y-%m-%d')
        if type(fin) is str:
            fin=dt.datetime.strptime(fin, '%Y-%m-%d')
        else:
            pass
        precios= blp.simpleHistoryRequest(lista_nemos,campo,startDate=inicio,endDate=dt.datetime.now(),periodicity=frecuencia)
        #nemos=lista_nemos
        #d={x: x for x in lista_nemos}        
        #caps_out=blp.simpleReferenceDataRequest(d,'INDX_MARKET_CAP')        
        return precios
# %% Metodologías CFAR
# Los datos

tickers=['CL1 Comdty','CO1 Comdty','CO2 Comdty','DH1 Comdty','TO1 Comdty']

especies=['WTI M1','Brent M1','Brent M3',' Dated Brent 1m','Dubai 1m']


#Tambien entrega  el valor numérico

#%% CLASSES

class Company(object):
    def __init__(self,name):
        self.name=name
        self.portfolios={}
      
    def getName(self):
        return self.name
    
    def getPortfolios(self):
        
        return pd.DataFrame()
    
    def addPortfolio(self,portfolio):
        """
        Adds a portfolio to the company

        Parameters
        ----------
        portfolio : str
            name of the new portfolio.

        Returns
        -------
        None.

        """

class Hedge(object):
    "Clase Cobertura. Superclase para diferentes tipos de instrumentos de cobertura de riesgos"
    def __init__(self,exchange,subyacente,nocional,vencimiento,strike):
        self.exchange=exchange
        self.subyacente=subyacente
        self.nocional=nocional
        self.vencimiento=vencimiento #fracción de año al vencimiento
        self.strike=strike
        self.histPrices=None
    
    def getExchange():
        return self.exchange
    
    
    def getSubyacente():
        return self.subyacente
    
    
    def getVencimiento():
        return self.vencimiento
    
    
    def getStrike():
        return self.strike
    
    
    def setPrices(self,preciosHistoricos):
        "Fija una serie de precio histórica para efectos de valoración"
        self.histPrices=preciosHistoricos

        
class Futuro(Hedge):
    "Subclase de Hedge que describe los futuros lineales (P_t)"
    
    def __init__(self,exchange,subyacente,nocional,vencimiento,pCompra,spot):
        Hedge.__init__(self, exchange,subyacente,nocional,vencimiento,pCompra)
        self.strike=pCompra
        self.spot=spot
        self.settlementPrice=None
    
    def set_Price(self, settlementPrice):
        self.settlementPrice=settlementPrice
        
    def mark2fv(self,r):
        """
        Método que valora la utilidad o pérdida frente a un fair value. 
        Se usa precio neutral al riesgo (no arbitraje) 

        Parameters
        ----------
        r : float
            Tasa libre de riesgo en términos efectivos anuales.

        Returns
        -------
        float.
            PnL en precisión decimal flotante (Numero real)

        """
        t=self.getVencimiento()
        fv=self.spot(1+r)**(t)
        return fv*self.nocional
    
    def mark2market(self,marketPrice):
        """
        Método que valora la utilidad o pérdida de la posición en futuros
        frente a un precio de mercado publicado por bolsa

        Parameters
        ----------
        marketPrice : float
            Precio de mercado al cierre de la bolsa.

        Returns
        -------
        float.
            Valor a precios de mercado en precisión decimal flotante (Numero real)

        """
        return marketPrice*self.nocional
    
    def pnl(self,posicion):
        """
        Método que valora la utilidad o pérdida de la posición en futuros
        frente a un precio de mercado publicado por bolsa

        Parameters
        ----------
        posicion : int
            Posición en el derivado: 1= Largo, -1= Corto.

        Returns
        -------
        float.
            Valor a precios de mercado en precisión decimal flotante (Numero real)

        """
        assert not self.settlementPrice is None,'No hay precio de settlement'
        try:
            pnl=posicion*(self.strike-self.settlementPrice)*self.nocional
        except ValueError:
            if self.settlementPrice is None:
                print('Precio de cierre en bolsa no encontrado')
        return pnl
        
        
class CommoditySwap(Hedge):
    """ Clase que define un Swap de Commodities"""
    def __init__(self,subyacente,vencimiento,exchange,preciosFija,preciosFlotante,strike,nocional,lookBack):
        Hedge.__init__(self,exchange,subyacente,nocional,vencimiento,strike)
        self.exchange=exchange
        self.subyacente=subyacente
        self.preciosFija=preciosFija
        self.preciosFlotante=preciosFlotante
        self.strike=strike
        self.nocional=nocional
        self.lookback=lookBack

    def getExchange():
        return self.exchange
    
    

            
       
# Construye el portafolio    
class Portfolio(object):
    def __init__(self,name):
        self.name=name
        self.deals={}
        
        
        
    def addDeal(self,deal):
        """Agrega un nuevo Deal al portafolio"""
        self.deals[str(deal.code)+str(deal.posicion)+str(deal.producto)]=deal
        print ('El Deal '+str(deal.code)+'ha sido añadido al portafolio')
             
            
# Construír los Deals
class Deal(object):
        def __init__(self,code:str,tLink,physical,dealType,differential,counterparty,closureDate:datetime,incoterm,reference):
            """
            Initializes a new instance of the Deal class.
            Args:
                product (str): The product being traded.
                counterparty (str): The counterparty involved in the trade.
                buy-side: Physical buy side of the deal 
                sell-side: Physical sell side of the deal
                baseDate (datetime): The date on which the trade was executed.
                incoterm (str): The incoterm used for the trade.
                reference (str): A reference number for the trade.
            """
            self.code=code
            self.tLink=tLink
            self.physical={'Apiay':0,
                           'Mares':0,
                           'Castilla':0,
                           'Vasconia':0,
                           'Murban':0,
                           'Fuel Oil':0,
                           }
            self.dealType=None # Tipo de Deal : Equity o terceros
            self.differential=differential
            self.counterparty=counterparty
            self.baseDate=closureDate
            self.incoterm=incoterm
            self.destination=None
            self.reference=reference
            self.isFrame=False
            self.hedgeBook={}
            
        def addHedge(self,hedge):
            """Añade un Hedge al portafolio"""
            print('La Cobertura '+hedge.code+' ha sido añadida al Deal')
            
        def addProduct(self,producto):
            """Añade un producto al deal"""
            print('El producto '+ producto +' ha sido añadida al Deal')
                      
        def changeHedge(self,hedgeToRemove,hedgeToPlace):
            """Cambia características de una Cobertura"""
            print('La Cobertura ha sido modificada:')
            return hedgeToPlace

        

        
        
        
        
        
        
        
        
        
        
            
            