import logging
import time
import sys
from typing import Optional, Tuple

import pandas as pd

sys.path.extend(['..', '.'])
import kis_auth as ka

# Configure logging.
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock limit-order number lookup [OverseasStock-071]
##############################################################################################

def algo_ordno(
        cano: str,  # [Required] Account number
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 01)
        trad_dt: str,  # [Required] Trade date
        FK200: str = "",  # Pagination search context (FK200)
        NK200: str = "",  # Pagination key (NK200)
        tr_cont: str = "",  # Pagination status flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Look up order numbers for TWAP and VWAP orders.
    
    Args:
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01)
        trad_dt (str): [Required] Trade date
        FK200 (str): Pagination search context (FK200)
        NK200 (str): Pagination key (NK200)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Overseas stock limit-order numbers
        
    Example:
        >>> df = algo_ordno(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, trad_dt="20250619")
        >>> print(df)
    """

    if cano == "":
        raise ValueError("cano is required")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '01')")

    if trad_dt == "":
        raise ValueError("trad_dt is required")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "TTTS6058R"  # Look up overseas stock limit order numbers.

    api_url = "/uapi/overseas-stock/v1/trading/algo-ordno"

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "TRAD_DT": trad_dt,  # Trading date
        "CTX_AREA_FK200": FK200,  # Pagination search context (FK200)
        "CTX_AREA_NK200": NK200  # Pagination key (NK200)
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont
        FK200 = res.getBody().ctx_area_fk200
        NK200 = res.getBody().ctx_area_nk200

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return algo_ordno(
                cano, acnt_prdt_cd, trad_dt, FK200, NK200, "N", dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > U.S. daytime stock orders [v1_OverseasStock-026]
##############################################################################################

def daytime_order(
        order_dv: str,  # Order side (buy or sell)
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        ovrs_excg_cd: str,  # Overseas exchange code
        pdno: str,  # Product number
        ord_qty: str,  # Order quantity
        ovrs_ord_unpr: str,  # Overseas order price per share
        ctac_tlno: str,  # Contact phone number
        mgco_aptm_odno: str,  # Asset manager's designated order number
        ord_svr_dvsn_cd: str,  # Order server classification code
        ord_dvsn: str,  # Order type

) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    U.S. daytime stock orders [v1_OverseasStock-026]
    Submit a U.S. daytime stock order and return the response as a DataFrame.
    
    Args:
        order_dv (str): Order side (buy or sell)
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        ovrs_excg_cd (str): NASD: Nasdaq / NYSE: New York / AMEX: American Stock Exchange
        pdno (str): Stock symbol
        ord_qty (str): Check the minimum order size and lot size for the overseas exchange
        ovrs_ord_unpr (str): Price per share, including decimals. Enter "0" for market orders.
        ctac_tlno (str): " "
        mgco_aptm_odno (str): " "
        ord_svr_dvsn_cd (str): "0"
        ord_dvsn (str): U.S. buy/sell orders: 00 for limit. Daytime trading accepts limit orders only.
        
    Returns:
        Optional[pd.DataFrame]: U.S. daytime stock order data
        
    Example:
        >>> df = daytime_order(
        ...     order_dv="buy",
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     ovrs_excg_cd="NASD",
        ...     pdno="AAPL",
        ...     ord_qty="10",
        ...     ovrs_ord_unpr="150.00",
        ...     ctac_tlno="01012345678",
        ...     mgco_aptm_odno="",
        ...     ord_svr_dvsn_cd="0",
        ...     ord_dvsn="00"
        ... )
        >>> print(df)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '12345678')")
        raise ValueError("cano is required. (e.g. '12345678')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NASD')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NASD')")
    if not pdno:
        logger.error("pdno is required. (e.g. 'AAPL')")
        raise ValueError("pdno is required. (e.g. 'AAPL')")
    if not ord_qty:
        logger.error("ord_qty is required. (e.g. '10')")
        raise ValueError("ord_qty is required. (e.g. '10')")
    if not ovrs_ord_unpr:
        logger.error("ovrs_ord_unpr is required. (e.g. '150.00')")
        raise ValueError("ovrs_ord_unpr is required. (e.g. '150.00')")
    if not ord_svr_dvsn_cd:
        logger.error("ord_svr_dvsn_cd is required. (e.g. '0')")
        raise ValueError("ord_svr_dvsn_cd is required. (e.g. '0')")
    if not ord_dvsn:
        logger.error("ord_dvsn is required. (e.g. '00')")
        raise ValueError("ord_dvsn is required. (e.g. '00')")

    if order_dv == "buy":
        tr_id = "TTTS6036U"
    elif order_dv == "sell":
        tr_id = "TTTS6037U"
    else:
        logger.error("Invalid order_dv. (e.g. 'buy' or 'sell')")
        raise ValueError("Invalid order_dv. (e.g. 'buy' or 'sell')")

    api_url = "/uapi/overseas-stock/v1/trading/daytime-order"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "PDNO": pdno,
        "ORD_QTY": ord_qty,
        "OVRS_ORD_UNPR": ovrs_ord_unpr,
        "CTAC_TLNO": ctac_tlno,
        "MGCO_APTM_ODNO": mgco_aptm_odno,
        "ORD_SVR_DVSN_CD": ord_svr_dvsn_cd,
        "ORD_DVSN": ord_dvsn,
    }

    res = ka._url_fetch(api_url=api_url,
                        ptr_id=tr_id,
                        tr_cont="",
                        params=params,
                        postFlag=True)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            dataframe = pd.DataFrame(output_data)
        else:
            dataframe = pd.DataFrame()

        logger.info("Data fetch complete.")
        return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > U.S. daytime stock order amendments and cancellations [v1_OverseasStock-027]
##############################################################################################

def daytime_order_rvsecncl(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        ovrs_excg_cd: str,  # Overseas exchange code
        pdno: str,  # Product number
        orgn_odno: str,  # Original order number
        rvse_cncl_dvsn_cd: str,  # Amendment or cancellation code
        ord_qty: str,  # Order quantity
        ovrs_ord_unpr: str,  # Overseas order price per share
        ctac_tlno: str,  # Contact phone number
        mgco_aptm_odno: str,  # Asset manager's designated order number
        ord_svr_dvsn_cd: str,  # Order server classification code

) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    U.S. daytime stock order amendment or cancellation [v1_OverseasStock-027]
    Amend or cancel a U.S. daytime stock order and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        ovrs_excg_cd (str): NASD: Nasdaq / NYSE: New York / AMEX: American Stock Exchange
        pdno (str): Stock symbol
        orgn_odno (str): Original order number to amend or cancel
        rvse_cncl_dvsn_cd (str): 01: amend, 02: cancel
        ord_qty (str): Order quantity
        ovrs_ord_unpr (str): Price per share, including decimals
        ctac_tlno (str): Contact phone number
        mgco_aptm_odno (str): Asset manager's designated order number
        ord_svr_dvsn_cd (str): Order server classification code
        
    Returns:
        Optional[pd.DataFrame]: U.S. daytime stock order amendment or cancellation data
        
    Example:
        >>> df = daytime_order_rvsecncl(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     ovrs_excg_cd="NASD",
        ...     pdno="AAPL",
        ...     orgn_odno="1234567890",
        ...     rvse_cncl_dvsn_cd="01",
        ...     ord_qty="100",
        ...     ovrs_ord_unpr="150.00",
        ...     ctac_tlno="01012345678",
        ...     mgco_aptm_odno="000000000001",
        ...     ord_svr_dvsn_cd="0"
        ... )
        >>> print(df)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '12345678')")
        raise ValueError("cano is required. (e.g. '12345678')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NASD')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NASD')")
    if not pdno:
        logger.error("pdno is required. (e.g. 'AAPL')")
        raise ValueError("pdno is required. (e.g. 'AAPL')")
    if not orgn_odno:
        logger.error("orgn_odno is required. (e.g. '1234567890')")
        raise ValueError("orgn_odno is required. (e.g. '1234567890')")
    if rvse_cncl_dvsn_cd not in ["01", "02"]:
        logger.error("rvse_cncl_dvsn_cd is required. (e.g. '01' or '02')")
        raise ValueError("rvse_cncl_dvsn_cd is required. (e.g. '01' or '02')")
    if not ord_qty:
        logger.error("ord_qty is required. (e.g. '100')")
        raise ValueError("ord_qty is required. (e.g. '100')")
    if not ovrs_ord_unpr:
        logger.error("ovrs_ord_unpr is required. (e.g. '150.00')")
        raise ValueError("ovrs_ord_unpr is required. (e.g. '150.00')")
    if not ord_svr_dvsn_cd:
        logger.error("ord_svr_dvsn_cd is required. (e.g. '0')")
        raise ValueError("ord_svr_dvsn_cd is required. (e.g. '0')")

    tr_id = "TTTS6038U"

    api_url = "/uapi/overseas-stock/v1/trading/daytime-order-rvsecncl"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "PDNO": pdno,
        "ORGN_ODNO": orgn_odno,
        "RVSE_CNCL_DVSN_CD": rvse_cncl_dvsn_cd,
        "ORD_QTY": ord_qty,
        "OVRS_ORD_UNPR": ovrs_ord_unpr,
        "CTAC_TLNO": ctac_tlno,
        "MGCO_APTM_ODNO": mgco_aptm_odno,
        "ORD_SVR_DVSN_CD": ord_svr_dvsn_cd,
    }

    res = ka._url_fetch(api_url=api_url,
                        ptr_id=tr_id,
                        tr_cont="",
                        params=params,
                        postFlag=True
                        )

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            dataframe = pd.DataFrame(output_data)
        else:
            dataframe = pd.DataFrame()

        logger.info("Data fetch complete.")
        return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas margin by currency [OverseasStock-035]
##############################################################################################

def foreign_margin(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        tr_cont: str = "",  # Pagination status flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth (default: 10)
) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Overseas margin by currency [OverseasStock-035]
    Retrieve overseas margin by currency and return the response as a DataFrame.
    
    Args:
        cano (str): Account number (required)
        acnt_prdt_cd (str): Account product code (required)
        tr_cont (str): Pagination status flag (default: "")
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Overseas margin by currency
        
    Example:
        >>> df = foreign_margin("12345678", "01")
        >>> print(df)
    """
    # Validate required parameters.
    if not cano:
        logger.error("cano is required. (e.g. '12345678')")
        raise ValueError("cano is required. (e.g. '12345678')")

    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "TTTC2101R"

    api_url = "/uapi/overseas-stock/v1/trading/foreign-margin"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
    }

    # Call the API.
    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return foreign_margin(
                cano,
                acnt_prdt_cd,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock limit-order execution details [OverseasStock-070]
##############################################################################################

def inquire_algo_ccnl(
        cano: str,  # [Required] Account number
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 01)
        ord_dt: str = "",  # Order date
        ord_gno_brno: str = "",  # Branch number that assigned the order number
        odno: str = "",  # Order number (from the limit-order number lookup TTTC6058R)
        ttlz_icld_yn: str = "",  # Whether to include totals
        NK200: str = "",  # Pagination key (NK200)
        FK200: str = "",  # Pagination context (FK200)
        tr_cont: str = "",  # Pagination status flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        dataframe3: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 3
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Look up execution details for overseas stock TWAP and VWAP orders. Look up the limit-order number before calling this API.
    
    Args:
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01)
        ord_dt (str): Order date
        ord_gno_brno (str): Branch number that assigned the order number
        odno (str): Order number (from the limit-order number lookup TTTC6058R)
        ttlz_icld_yn (str): Whether to include totals
        NK200 (str): Pagination key (NK200)
        FK200 (str): Pagination context (FK200)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        dataframe3 (Optional[pd.DataFrame]): Accumulated DataFrame 3
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Execution details (output, output3)
        
    Example:
        >>> result, result3 = inquire_algo_ccnl(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod)
        >>> print(result)
        >>> print(result3)
    """

    if cano == "":
        raise ValueError("cano is required")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            dataframe = pd.DataFrame()
        if dataframe3 is None:
            dataframe3 = pd.DataFrame()
        return dataframe, dataframe3

    tr_id = "TTTS6059R"  # Look up overseas stock limit order fills.

    api_url = "/uapi/overseas-stock/v1/trading/inquire-algo-ccnl"

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "ORD_DT": ord_dt,  # Order date
        "ORD_GNO_BRNO": ord_gno_brno,  # Branch number that assigned the order number
        "ODNO": odno,  # Order number
        "TTLZ_ICLD_YN": ttlz_icld_yn,  # Whether to include totals
        "CTX_AREA_NK200": NK200,  # Pagination key (NK200)
        "CTX_AREA_FK200": FK200  # Pagination context (FK200)
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        current_data3 = pd.DataFrame(res.getBody().output3)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        if dataframe3 is not None:
            dataframe3 = pd.concat([dataframe3, current_data3], ignore_index=True)
        else:
            dataframe3 = current_data3

        tr_cont = res.getHeader().tr_cont
        NK200 = res.getBody().ctx_area_nk200
        FK200 = res.getBody().ctx_area_fk200

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return inquire_algo_ccnl(
                cano, acnt_prdt_cd, ord_dt, ord_gno_brno, odno, ttlz_icld_yn,
                NK200, FK200, "N", dataframe, dataframe3, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe, dataframe3
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock balances [v1_OverseasStock-006]
##############################################################################################

def inquire_balance(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        ovrs_excg_cd: str,  # Overseas exchange code
        tr_crcy_cd: str,  # Trading currency code
        FK200: str = "",  # Pagination search context (FK200)
        NK200: str = "",  # Pagination key (NK200)
        env_dv: str = "real",  # Live or paper trading mode
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Overseas stock balances [v1_OverseasStock-006]
    Retrieve overseas stock balances and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        ovrs_excg_cd (str): Paper trading: NASD: Nasdaq, NYSE: New York, AMEX: American Stock Exchange. Live trading: NASD: all U.S. exchanges, NAS: Nasdaq, NYSE: New York, AMEX: American Stock Exchange. Both: SEHK: Hong Kong, SHAA: Shanghai, SZAA: Shenzhen, TKSE: Japan, HASE: Hanoi, VNSE: Ho Chi Minh City.
        tr_crcy_cd (str): USD: U.S. dollar, HKD: Hong Kong dollar, CNY: Chinese yuan, JPY: Japanese yen, VND: Vietnamese dong
        FK200 (str): Leave blank for the first page. For later pages, use CTX_AREA_FK200 from the previous response.
        NK200 (str): Leave blank for the first page. For later pages, use CTX_AREA_NK200 from the previous response.
        env_dv (str): Trading environment (real: live, demo: paper)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock balance data
        
    Example:
        >>> df1, df2 = inquire_balance(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     ovrs_excg_cd="NASD",
        ...     tr_crcy_cd="USD",
        ...     FK200="",
        ...     NK200=""
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '810XXXXX')")
        raise ValueError("cano is required. (e.g. '810XXXXX')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NASD')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NASD')")
    if not tr_crcy_cd:
        logger.error("tr_crcy_cd is required. (e.g. 'USD')")
        raise ValueError("tr_crcy_cd is required. (e.g. 'USD')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    # Set the transaction ID for live or paper trading.
    if env_dv == "real":
        tr_id = "TTTS3012R"  # Live trading transaction ID
    elif env_dv == "demo":
        tr_id = "VTTS3012R"  # Paper trading transaction ID
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    api_url = "/uapi/overseas-stock/v1/trading/inquire-balance"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "TR_CRCY_CD": tr_crcy_cd,
        "CTX_AREA_FK200": FK200,
        "CTX_AREA_NK200": NK200,
    }

    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()
        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()
        tr_cont, FK200, NK200 = res.getHeader().tr_cont, res.getBody().ctx_area_fk200, res.getBody().ctx_area_nk200

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_balance(
                cano,
                acnt_prdt_cd,
                ovrs_excg_cd,
                tr_crcy_cd,
                FK200,
                NK200,
                env_dv,
                dataframe1,
                dataframe2,
                "N",
                depth + 1,
                max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock order execution history [v1_OverseasStock-007]
##############################################################################################

def inquire_ccnl(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        pdno: str,  # Product number
        ord_strt_dt: str,  # Order start date
        ord_end_dt: str,  # Order end date
        sll_buy_dvsn: str,  # Buy or sell side
        ccld_nccs_dvsn: str,  # Filled or unfilled status
        sort_sqn: str,  # Sort order
        ord_dt: str,  # Order date
        ord_gno_brno: str,  # Branch number that assigned the order number
        odno: str,  # Order number
        ovrs_excg_cd: str = "",  # Overseas exchange code
        NK200: str = "",  # Pagination key (NK200)
        FK200: str = "",  # Pagination search context (FK200)
        env_dv: str = "real",  # Live or paper trading mode
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Overseas stock order execution history [v1_OverseasStock-007]
    Retrieve overseas stock order execution history and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        pdno (str): Enter "%" for all symbols. Paper trading accepts only "" (all symbols).
        ord_strt_dt (str): YYYYMMDD in the exchange's local time
        ord_end_dt (str): YYYYMMDD in the exchange's local time
        sll_buy_dvsn (str): 00: all, 01: sell, 02: buy. Paper trading accepts only "00" (all).
        ccld_nccs_dvsn (str): 00: all, 01: filled, 02: unfilled. Paper trading accepts only "00" (all).
        ovrs_excg_cd (str): Enter "%" for all symbols. NASD: all U.S. exchanges (Nasdaq, New York, American Stock Exchange), NYSE: New York, AMEX: American Stock Exchange, SEHK: Hong Kong, SHAA: Shanghai, SZAA: Shenzhen, TKSE: Japan, HASE: Hanoi, VNSE: Ho Chi Minh City. Paper trading accepts only "" (all).
        sort_sqn (str): DS: ascending, AS: descending. Paper trading always uses DS (ascending).
        ord_dt (str): Set to "" (blank)
        ord_gno_brno (str): Set to "" (blank)
        odno (str): Set to "" (blank). Searching by order number is unsupported.
        NK200 (str): Leave blank for the first page. For later pages, use CTX_AREA_NK200 from the previous response.
        FK200 (str): Leave blank for the first page. For later pages, use CTX_AREA_FK200 from the previous response.
        env_dv (str): Trading environment (real: live, demo: paper)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Overseas stock order execution history
        
    Example:
        >>> df = inquire_ccnl(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     pdno="%",
        ...     ord_strt_dt="20211027",
        ...     ord_end_dt="20211027",
        ...     sll_buy_dvsn="00",
        ...     ccld_nccs_dvsn="00",
        ...     ovrs_excg_cd="%%",
        ...     sort_sqn="DS",
        ...     ord_dt="",
        ...     ord_gno_brno="02111",
        ...     odno="",
        ...     NK200="",
        ...     FK200=""
        ... )
        >>> print(df)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '810XXXXX')")
        raise ValueError("cano is required. (e.g. '810XXXXX')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ord_strt_dt:
        logger.error("ord_strt_dt is required. (e.g. '20211027')")
        raise ValueError("ord_strt_dt is required. (e.g. '20211027')")
    if not ord_end_dt:
        logger.error("ord_end_dt is required. (e.g. '20211027')")
        raise ValueError("ord_end_dt is required. (e.g. '20211027')")
    if not sll_buy_dvsn:
        logger.error("sll_buy_dvsn is required. (e.g. '00')")
        raise ValueError("sll_buy_dvsn is required. (e.g. '00')")
    if not ccld_nccs_dvsn:
        logger.error("ccld_nccs_dvsn is required. (e.g. '00')")
        raise ValueError("ccld_nccs_dvsn is required. (e.g. '00')")
    if not sort_sqn:
        logger.error("sort_sqn is required. (e.g. 'DS')")
        raise ValueError("sort_sqn is required. (e.g. 'DS')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the transaction ID for live or paper trading.
    if env_dv == "real":
        tr_id = "TTTS3035R"  # Live trading transaction ID
    elif env_dv == "demo":
        tr_id = "VTTS3035R"  # Paper trading transaction ID
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    api_url = "/uapi/overseas-stock/v1/trading/inquire-ccnl"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "PDNO": pdno,
        "ORD_STRT_DT": ord_strt_dt,
        "ORD_END_DT": ord_end_dt,
        "SLL_BUY_DVSN": sll_buy_dvsn,
        "CCLD_NCCS_DVSN": ccld_nccs_dvsn,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "SORT_SQN": sort_sqn,
        "ORD_DT": ord_dt,
        "ORD_GNO_BRNO": ord_gno_brno,
        "ODNO": odno,
        "CTX_AREA_NK200": NK200,
        "CTX_AREA_FK200": FK200,
    }

    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont, NK200, FK200 = res.getHeader().tr_cont, res.getBody().ctx_area_nk200, res.getBody().ctx_area_fk200

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_ccnl(
                cano=cano,
                acnt_prdt_cd=acnt_prdt_cd,
                pdno=pdno,
                ord_strt_dt=ord_strt_dt,
                ord_end_dt=ord_end_dt,
                sll_buy_dvsn=sll_buy_dvsn,
                ccld_nccs_dvsn=ccld_nccs_dvsn,
                ovrs_excg_cd=ovrs_excg_cd,
                sort_sqn=sort_sqn,
                ord_dt=ord_dt,
                ord_gno_brno=ord_gno_brno,
                odno=odno,
                NK200=NK200,
                FK200=FK200,
                env_dv=env_dv,
                tr_cont="N",
                dataframe=dataframe,
                depth=depth + 1,
                max_depth=max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock open orders [v1_OverseasStock-005]
##############################################################################################

def inquire_nccs(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        ovrs_excg_cd: str,  # Overseas exchange code
        sort_sqn: str,  # Sort order
        FK200: str,  # Pagination search context (FK200)
        NK200: str,  # Pagination key (NK200)
        env_dv: str = "real",  # Live or paper trading mode
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Overseas stock open orders [v1_OverseasStock-005]
    Retrieve overseas stock open orders and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        ovrs_excg_cd (str): NASD: Nasdaq, NYSE: New York, AMEX: American Stock Exchange, SEHK: Hong Kong, SHAA: Shanghai, SZAA: Shenzhen, TKSE: Japan, HASE: Hanoi, VNSE: Ho Chi Minh City. NASD searches all U.S. exchanges. Other codes search only the specified exchange. Pagination requires a nonblank exchange code.
        sort_sqn (str): DS: ascending, all other values: descending. For header tr_id TTTS3018R, use "" (blank).
        FK200 (str): Leave blank for the first page. For later pages, use CTX_AREA_FK200 from the previous response.
        NK200 (str): Leave blank for the first page. For later pages, use CTX_AREA_NK200 from the previous response.
        env_dv (str): Trading environment (real: live, demo: paper)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Overseas stock open orders
        
    Example:
        >>> df = inquire_nccs(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     ovrs_excg_cd="NYSE",
        ...     sort_sqn="DS",
        ...     FK200="",
        ...     NK200=""
        ... )
        >>> print(df)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '810XXXXX')")
        raise ValueError("cano is required. (e.g. '810XXXXX')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NYSE')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NYSE')")
    if not sort_sqn:
        logger.error("sort_sqn is required. (e.g. 'DS')")
        raise ValueError("sort_sqn is required. (e.g. 'DS')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "TTTS3018R"

    api_url = "/uapi/overseas-stock/v1/trading/inquire-nccs"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "SORT_SQN": sort_sqn,
        "CTX_AREA_FK200": FK200,
        "CTX_AREA_NK200": NK200,
    }

    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont, NK200, FK200 = res.getHeader().tr_cont, res.getBody().ctx_area_nk200, res.getBody().ctx_area_fk200

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_nccs(
                cano=cano,
                acnt_prdt_cd=acnt_prdt_cd,
                ovrs_excg_cd=ovrs_excg_cd,
                sort_sqn=sort_sqn,
                FK200=FK200,
                NK200=NK200,
                env_dv=env_dv,
                tr_cont="N",
                dataframe=dataframe,
                depth=depth + 1,
                max_depth=max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        # Return the collected data if present, or an empty DataFrame.
        if dataframe is not None and not dataframe.empty:
            logger.info("Returning already collected data due to API error.")
            return dataframe
        else:
            return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Settlement-based overseas stock balances [OverseasStock-064]
##############################################################################################

def inquire_paymt_stdr_balance(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        bass_dt: str,  # Reference date
        wcrc_frcr_dvsn_cd: str,  # KRW or foreign currency code
        inqr_dvsn_cd: str,  # Query type code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        dataframe3: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output3
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Settlement-based overseas stock balances [OverseasStock-064]
    Retrieve settlement-based overseas stock balances and return the response as a DataFrame.
    
    Args:
        cano (str): Account number
        acnt_prdt_cd (str): Account product code
        bass_dt (str): Reference date
        wcrc_frcr_dvsn_cd (str): Currency basis (01: KRW, 02: foreign currency)
        inqr_dvsn_cd (str): Query category (00: all, 01: regular, 02: fractional shares)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        dataframe3 (Optional[pd.DataFrame]): Accumulated DataFrame for output3
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]: Settlement-based overseas stock balances
        
    Example:
        >>> df1, df2, df3 = inquire_paymt_stdr_balance(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     bass_dt="20230630",
        ...     wcrc_frcr_dvsn_cd="01",
        ...     inqr_dvsn_cd="00"
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '12345678')")
        raise ValueError("cano is required. (e.g. '12345678')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not bass_dt:
        logger.error("bass_dt is required. (e.g. '20230630')")
        raise ValueError("bass_dt is required. (e.g. '20230630')")
    if not wcrc_frcr_dvsn_cd:
        logger.error("wcrc_frcr_dvsn_cd is required. (e.g. '01')")
        raise ValueError("wcrc_frcr_dvsn_cd is required. (e.g. '01')")
    if not inqr_dvsn_cd:
        logger.error("inqr_dvsn_cd is required. (e.g. '00')")
        raise ValueError("inqr_dvsn_cd is required. (e.g. '00')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame(), dataframe3 if dataframe3 is not None else pd.DataFrame()

    tr_id = "CTRP6010R"

    api_url = "/uapi/overseas-stock/v1/trading/inquire-paymt-stdr-balance"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "BASS_DT": bass_dt,
        "WCRC_FRCR_DVSN_CD": wcrc_frcr_dvsn_cd,
        "INQR_DVSN_CD": inqr_dvsn_cd,
    }

    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()
        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()
        # Process output3.
        if hasattr(res.getBody(), 'output3'):
            output_data = res.getBody().output3
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data3 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data3 = pd.DataFrame([output_data])

                if dataframe3 is not None:
                    dataframe3 = pd.concat([dataframe3, current_data3], ignore_index=True)
                else:
                    dataframe3 = current_data3
            else:
                if dataframe3 is None:
                    dataframe3 = pd.DataFrame()
        else:
            if dataframe3 is None:
                dataframe3 = pd.DataFrame()
        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_paymt_stdr_balance(
                cano=cano,
                acnt_prdt_cd=acnt_prdt_cd,
                bass_dt=bass_dt,
                wcrc_frcr_dvsn_cd=wcrc_frcr_dvsn_cd,
                inqr_dvsn_cd=inqr_dvsn_cd,
                dataframe1=dataframe1,
                dataframe2=dataframe2,
                dataframe3=dataframe3,
                tr_cont="N",
                depth=depth + 1,
                max_depth=max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2, dataframe3
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        # Return the collected data if present, or an empty DataFrame.
        if dataframe1 is not None and not dataframe1.empty:
            logger.info("Returning already collected data due to API error.")
            return dataframe1, dataframe2 if dataframe2 is not None else pd.DataFrame(), dataframe3 if dataframe3 is not None else pd.DataFrame()
        else:
            return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock profit and loss for a period [v1_OverseasStock-032]
##############################################################################################

def inquire_period_profit(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        ovrs_excg_cd: str,  # Overseas exchange code
        natn_cd: str,  # Country code
        crcy_cd: str,  # Currency code
        pdno: str,  # Product number
        inqr_strt_dt: str,  # Query start date
        inqr_end_dt: str,  # Query end date
        wcrc_frcr_dvsn_cd: str,  # KRW or foreign currency code
        FK200: str,  # Pagination search context (FK200)
        NK200: str,  # Pagination key (NK200)
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Overseas stock profit and loss for a period [v1_OverseasStock-032]
    Retrieve overseas stock profit and loss for a period and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        ovrs_excg_cd (str): Blank: all, NASD: United States, SEHK: Hong Kong, SHAA: China, TKSE: Japan, HASE: Vietnam
        natn_cd (str): Blank by default
        crcy_cd (str): Blank: all, USD: U.S. dollar, HKD: Hong Kong dollar, CNY: Chinese yuan, JPY: Japanese yen, VND: Vietnamese dong
        pdno (str): Blank: all
        inqr_strt_dt (str): YYYYMMDD
        inqr_end_dt (str): YYYYMMDD
        wcrc_frcr_dvsn_cd (str): 01: foreign currency, 02: KRW
        FK200 (str): Pagination search context (FK200)
        NK200 (str): Pagination key (NK200)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock profit and loss for the requested period
        
    Example:
        >>> df1, df2 = inquire_period_profit(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     ovrs_excg_cd="NASD",
        ...     natn_cd="",
        ...     crcy_cd="USD",
        ...     pdno="",
        ...     inqr_strt_dt="20230101",
        ...     inqr_end_dt="20231231",
        ...     wcrc_frcr_dvsn_cd="01",
        ...     FK200="",
        ...     NK200=""
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '12345678')")
        raise ValueError("cano is required. (e.g. '12345678')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NASD')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NASD')")
    if not crcy_cd:
        logger.error("crcy_cd is required. (e.g. 'USD')")
        raise ValueError("crcy_cd is required. (e.g. 'USD')")
    if not inqr_strt_dt:
        logger.error("inqr_strt_dt is required. (e.g. '20230101')")
        raise ValueError("inqr_strt_dt is required. (e.g. '20230101')")
    if not inqr_end_dt:
        logger.error("inqr_end_dt is required. (e.g. '20231231')")
        raise ValueError("inqr_end_dt is required. (e.g. '20231231')")
    if not wcrc_frcr_dvsn_cd:
        logger.error("wcrc_frcr_dvsn_cd is required. (e.g. '01')")
        raise ValueError("wcrc_frcr_dvsn_cd is required. (e.g. '01')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "TTTS3039R"

    api_url = "/uapi/overseas-stock/v1/trading/inquire-period-profit"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "NATN_CD": natn_cd,
        "CRCY_CD": crcy_cd,
        "PDNO": pdno,
        "INQR_STRT_DT": inqr_strt_dt,
        "INQR_END_DT": inqr_end_dt,
        "WCRC_FRCR_DVSN_CD": wcrc_frcr_dvsn_cd,
        "CTX_AREA_FK200": FK200,
        "CTX_AREA_NK200": NK200,
    }

    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()
        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()

        tr_cont, NK200, FK200 = res.getHeader().tr_cont, res.getBody().ctx_area_nk200, res.getBody().ctx_area_fk200

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_period_profit(
                cano=cano,
                acnt_prdt_cd=acnt_prdt_cd,
                ovrs_excg_cd=ovrs_excg_cd,
                natn_cd=natn_cd,
                crcy_cd=crcy_cd,
                pdno=pdno,
                inqr_strt_dt=inqr_strt_dt,
                inqr_end_dt=inqr_end_dt,
                wcrc_frcr_dvsn_cd=wcrc_frcr_dvsn_cd,
                FK200=FK200,
                NK200=NK200,
                dataframe1=dataframe1,
                dataframe2=dataframe2,
                tr_cont="N",
                depth=depth + 1,
                max_depth=max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        # Return the collected data if present, or an empty DataFrame.
        if dataframe1 is not None and not dataframe1.empty:
            logger.info("Returning already collected data due to API error.")
            return dataframe1, dataframe2 if dataframe2 is not None else pd.DataFrame()
        else:
            return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock daily trading history [OverseasStock-063]
##############################################################################################

def inquire_period_trans(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        erlm_strt_dt: str,  # Entry start date
        erlm_end_dt: str,  # Entry end date
        ovrs_excg_cd: str,  # Overseas exchange code
        pdno: str,  # Product number
        sll_buy_dvsn_cd: str,  # Buy or sell side code
        loan_dvsn_cd: str,  # Loan classification code
        FK100: str,  # Pagination search context (FK100)
        NK100: str,  # Pagination key (NK100)
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Overseas stock daily trading history [OverseasStock-063]
    Retrieve overseas stock daily trading history and return the response as a DataFrame.
    
    Args:
        cano (str): Account number
        acnt_prdt_cd (str): Account product code
        erlm_strt_dt (str): Registration start date (e.g. 20240420)
        erlm_end_dt (str): Registration end date (e.g. 20240520)
        ovrs_excg_cd (str): Overseas exchange code
        pdno (str): Product number
        sll_buy_dvsn_cd (str): Order side code (00: all, 01: sell, 02: buy)
        loan_dvsn_cd (str): Loan classification code
        FK100 (str): Pagination search context (FK100)
        NK100 (str): Pagination key (NK100)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock daily trading history
        
    Example:
        >>> df1, df2 = inquire_period_trans(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     erlm_strt_dt="20240420",
        ...     erlm_end_dt="20240520",
        ...     ovrs_excg_cd="NAS",
        ...     pdno="",
        ...     sll_buy_dvsn_cd="00",
        ...     loan_dvsn_cd="",
        ...     FK100="",
        ...     NK100=""
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '12345678')")
        raise ValueError("cano is required. (e.g. '12345678')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not erlm_strt_dt:
        logger.error("erlm_strt_dt is required. (e.g. '20240420')")
        raise ValueError("erlm_strt_dt is required. (e.g. '20240420')")
    if not erlm_end_dt:
        logger.error("erlm_end_dt is required. (e.g. '20240520')")
        raise ValueError("erlm_end_dt is required. (e.g. '20240520')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NAS')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NAS')")
    if not sll_buy_dvsn_cd:
        logger.error("sll_buy_dvsn_cd is required. (e.g. '00')")
        raise ValueError("sll_buy_dvsn_cd is required. (e.g. '00')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "CTOS4001R"

    api_url = "/uapi/overseas-stock/v1/trading/inquire-period-trans"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "ERLM_STRT_DT": erlm_strt_dt,
        "ERLM_END_DT": erlm_end_dt,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "PDNO": pdno,
        "SLL_BUY_DVSN_CD": sll_buy_dvsn_cd,
        "LOAN_DVSN_CD": loan_dvsn_cd,
        "CTX_AREA_FK100": FK100,
        "CTX_AREA_NK100": NK100,
    }

    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()
        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()

        tr_cont, NK100, FK100 = res.getHeader().tr_cont, res.getBody().ctx_area_nk100, res.getBody().ctx_area_fk100

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_period_trans(
                cano=cano,
                acnt_prdt_cd=acnt_prdt_cd,
                erlm_strt_dt=erlm_strt_dt,
                erlm_end_dt=erlm_end_dt,
                ovrs_excg_cd=ovrs_excg_cd,
                pdno=pdno,
                sll_buy_dvsn_cd=sll_buy_dvsn_cd,
                loan_dvsn_cd=loan_dvsn_cd,
                FK100=FK100,
                NK100=NK100,
                dataframe1=dataframe1,
                dataframe2=dataframe2,
                tr_cont="N",
                depth=depth + 1,
                max_depth=max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        # Return the collected data if present, or an empty DataFrame.
        if dataframe1 is not None and not dataframe1.empty:
            logger.info("Returning already collected data due to API error.")
            return dataframe1, dataframe2 if dataframe2 is not None else pd.DataFrame()
        else:
            return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Execution-based current overseas stock balances [v1_OverseasStock-008]
##############################################################################################

def inquire_present_balance(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        wcrc_frcr_dvsn_cd: str,  # KRW or foreign currency code
        natn_cd: str,  # Country code
        tr_mket_cd: str,  # Trading market code
        inqr_dvsn_cd: str,  # Query type code
        env_dv: str = "real",  # Live or paper trading mode
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        dataframe3: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output3
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Execution-based current overseas stock balances [v1_OverseasStock-008]
    Retrieve current overseas stock balances based on executions and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        wcrc_frcr_dvsn_cd (str): 01: KRW, 02: foreign currency
        natn_cd (str): 000: all, 840: United States, 344: Hong Kong, 156: China, 392: Japan, 704: Vietnam
        tr_mket_cd (str): Exchange codes by NATN_CD. 000: 00 all. 840: 00 all, 01 Nasdaq (NASD), 02 New York (NYSE), 03 U.S. Pink Sheets, 04 U.S. OTCBB, 05 American Stock Exchange (AMEX). 156: 00 all, 01 Shanghai B, 02 Shenzhen B, 03 Shanghai A, 04 Shenzhen A. 392: 01 Japan. 704: 01 Hanoi, 02 Ho Chi Minh City. 344: 01 Hong Kong, 02 Hong Kong CNY, 03 Hong Kong USD.
        inqr_dvsn_cd (str): 00: all, 01: regular overseas stocks, 02: fractional shares
        env_dv (str): Trading environment (real: live, demo: paper)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        dataframe3 (Optional[pd.DataFrame]): Accumulated DataFrame for output3
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]: Execution-based current overseas stock balances
        
    Example:
        >>> df1, df2, df3 = inquire_present_balance(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     wcrc_frcr_dvsn_cd="01",
        ...     natn_cd="000",
        ...     tr_mket_cd="00",
        ...     inqr_dvsn_cd="00"
        ... )
        >>> print(df1)
        >>> print(df2)
        >>> print(df3)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '810XXXXX')")
        raise ValueError("cano is required. (e.g. '810XXXXX')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not wcrc_frcr_dvsn_cd:
        logger.error("wcrc_frcr_dvsn_cd is required. (e.g. '01')")
        raise ValueError("wcrc_frcr_dvsn_cd is required. (e.g. '01')")
    if not natn_cd:
        logger.error("natn_cd is required. (e.g. '000')")
        raise ValueError("natn_cd is required. (e.g. '000')")
    if not tr_mket_cd:
        logger.error("tr_mket_cd is required. (e.g. '00')")
        raise ValueError("tr_mket_cd is required. (e.g. '00')")
    if not inqr_dvsn_cd:
        logger.error("inqr_dvsn_cd is required. (e.g. '00')")
        raise ValueError("inqr_dvsn_cd is required. (e.g. '00')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame(), dataframe3 if dataframe3 is not None else pd.DataFrame()

    # Set the transaction ID for live or paper trading.
    if env_dv == "real":
        tr_id = "CTRP6504R"  # Live trading transaction ID
    elif env_dv == "demo":
        tr_id = "VTRP6504R"  # Paper trading transaction ID
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    api_url = "/uapi/overseas-stock/v1/trading/inquire-present-balance"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "WCRC_FRCR_DVSN_CD": wcrc_frcr_dvsn_cd,
        "NATN_CD": natn_cd,
        "TR_MKET_CD": tr_mket_cd,
        "INQR_DVSN_CD": inqr_dvsn_cd,
    }

    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()

        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()

        # Process output3.
        if hasattr(res.getBody(), 'output3'):
            output_data = res.getBody().output3
            if output_data:
                if isinstance(output_data, list):
                    current_data3 = pd.DataFrame(output_data)
                else:
                    current_data3 = pd.DataFrame([output_data])

                if dataframe3 is not None:
                    dataframe3 = pd.concat([dataframe3, current_data3], ignore_index=True)
                else:
                    dataframe3 = current_data3
            else:
                if dataframe3 is None:
                    dataframe3 = pd.DataFrame()
        else:
            if dataframe3 is None:
                dataframe3 = pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_present_balance(
                cano=cano,
                acnt_prdt_cd=acnt_prdt_cd,
                wcrc_frcr_dvsn_cd=wcrc_frcr_dvsn_cd,
                natn_cd=natn_cd,
                tr_mket_cd=tr_mket_cd,
                inqr_dvsn_cd=inqr_dvsn_cd,
                env_dv=env_dv,
                dataframe1=dataframe1,
                dataframe2=dataframe2,
                dataframe3=dataframe3,
                tr_cont="N",
                depth=depth + 1,
                max_depth=max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2, dataframe3
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        # Return the collected data if present, or an empty DataFrame.
        if dataframe1 is not None and not dataframe1.empty:
            logger.info("Returning already collected data due to API error.")
            return dataframe1, dataframe2 if dataframe2 is not None else pd.DataFrame(), dataframe3 if dataframe3 is not None else pd.DataFrame()
        else:
            return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Available buying power for overseas stocks [v1_OverseasStock-014]
##############################################################################################

def inquire_psamount(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        ovrs_excg_cd: str,  # Overseas exchange code
        ovrs_ord_unpr: str,  # Overseas order price per share
        item_cd: str,  # Stock symbol
        env_dv: str = "real",  # Live or paper trading mode
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Available buying power for overseas stocks [v1_OverseasStock-014]
    Retrieve available buying power for overseas stocks and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        ovrs_excg_cd (str): NASD: Nasdaq / NYSE: New York / AMEX: American Stock Exchange / SEHK: Hong Kong / SHAA: Shanghai / SZAA: Shenzhen / TKSE: Japan / HASE: Hanoi / VNSE: Ho Chi Minh City
        ovrs_ord_unpr (str): Overseas order price (23.8), with 23 integer digits and 8 fractional digits
        item_cd (str): Stock symbol
        env_dv (str): Trading environment (real: live, demo: paper)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Available buying power for overseas stocks
        
    Example:
        >>> df = inquire_psamount(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     ovrs_excg_cd="NASD",
        ...     ovrs_ord_unpr="1.4",
        ...     item_cd="QQQ"
        ... )
        >>> print(df)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required (8-digit account number).")
        raise ValueError("cano is required (8-digit account number).")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NASD')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NASD')")
    if not ovrs_ord_unpr:
        logger.error("ovrs_ord_unpr is required. (e.g. '1.4')")
        raise ValueError("ovrs_ord_unpr is required. (e.g. '1.4')")
    if not item_cd:
        logger.error("item_cd is required. (e.g. 'QQQ')")
        raise ValueError("item_cd is required. (e.g. 'QQQ')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the transaction ID for live or paper trading.
    if env_dv == "real":
        tr_id = "TTTS3007R"  # Live trading transaction ID
    elif env_dv == "demo":
        tr_id = "VTTS3007R"  # Paper trading transaction ID
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    api_url = "/uapi/overseas-stock/v1/trading/inquire-psamount"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "OVRS_ORD_UNPR": ovrs_ord_unpr,
        "ITEM_CD": item_cd,
    }

    res = ka._url_fetch(api_url=api_url, ptr_id=tr_id, tr_cont=tr_cont, params=params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_psamount(
                cano=cano,
                acnt_prdt_cd=acnt_prdt_cd,
                ovrs_excg_cd=ovrs_excg_cd,
                ovrs_ord_unpr=ovrs_ord_unpr,
                item_cd=item_cd,
                env_dv=env_dv,
                tr_cont="N",
                dataframe=dataframe,
                depth=depth + 1,
                max_depth=max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock market capitalization rankings [OverseasStock-047]
##############################################################################################

def market_cap(
        excd: str,  # Exchange name
        vol_rang: str,  # Trading volume filter
        keyb: str = "",  # NEXT KEY BUFF
        auth: str = "",  # User authorization information
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve overseas stock market capitalization rankings and return the response as a DataFrame.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        keyb (str): NEXT KEY BUFF (ex. "")
        auth (str): User authorization information (e.g. "")
        tr_cont (str): Pagination status flag (e.g. "")
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Market capitalization rankings (output1, output2)
        
    Example:
        >>> df1, df2 = market_cap(excd="SZS", vol_rang="1")
        >>> print(df1)
        >>> print(df2)
    """

    if excd == "":
        raise ValueError(
            "excd is required (e.g. 'NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄')")

    if vol_rang == "":
        raise ValueError(
            "vol_rang is required (e.g. '0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None or dataframe2 is None:
            return pd.DataFrame(), pd.DataFrame()
        else:
            return dataframe1, dataframe2

    tr_id = "HHDFS76350100"  # Rank overseas stocks by market capitalization.

    api_url = "/uapi/overseas-stock/v1/ranking/market-cap"

    params = {
        "EXCD": excd,  # Exchange name
        "VOL_RANG": vol_rang,  # Trading volume filter
        "KEYB": keyb,  # NEXT KEY BUFF
        "AUTH": auth,  # User authorization information
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        current_data1 = pd.DataFrame(res.getBody().output1, index=[0])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return market_cap(
                excd, vol_rang, keyb, auth, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock new highs and lows [OverseasStock-042]
##############################################################################################

def new_highlow(
        excd: str,  # [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        minx: str,  # [Required] Lookback in minutes (0: 1, 1: 2, 2: 3, 3: 5, 4: 10, 5: 15, 6: 20, 7: 30, 8: 60, 9: 120)
        vol_rang: str,  # [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        gubn: str,  # [Required] High/low category (0: new low, 1: new high)
        gubn2: str,  # [Required] Breakout category (0: temporary breakout, 1: sustained breakout)
        keyb: str = "",  # NEXT KEY BUFF
        auth: str = "",  # User authorization information
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Market Analysis > New highs and lows [OverseasStock-042]
    Retrieve new highs and lows for overseas stocks and return the response as a DataFrame.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        minx (str): [Required] Lookback in minutes (0: 1, 1: 2, 2: 3, 3: 5, 4: 10, 5: 15, 6: 20, 7: 30, 8: 60, 9: 120)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        gubn (str): [Required] High/low category (0: new low, 1: new high)
        gubn2 (str): [Required] Breakout category (0: temporary breakout, 1: sustained breakout)
        keyb (str): NEXT KEY BUFF
        auth (str): User authorization information
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> output1, output2 = new_highlow(excd="AMS", minx="0", vol_rang="0", gubn="1", gubn2="1")
        >>> print(output1)
        >>> print(output2)
    """

    if excd == "":
        raise ValueError("excd is required (e.g. 'NYS')")

    if minx == "":
        raise ValueError("minx is required (e.g. '0')")

    if vol_rang == "":
        raise ValueError("vol_rang is required (e.g. '0')")

    if gubn == "":
        raise ValueError("gubn is required (e.g. '1')")

    if gubn2 == "":
        raise ValueError("gubn2 is required (e.g. '1')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76300000"  # Look up new highs and lows for overseas stocks.

    api_url = "/uapi/overseas-stock/v1/ranking/new-highlow"

    params = {
        "EXCD": excd,
        "MINX": minx,
        "VOL_RANG": vol_rang,
        "GUBN": gubn,
        "GUBN2": gubn2,
        "KEYB": keyb,
        "AUTH": auth
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 as an object.
        current_data1 = pd.DataFrame([res.getBody().output1])

        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 as an array.
        current_data2 = pd.DataFrame(res.getBody().output2)

        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return new_highlow(
                excd, minx, vol_rang, gubn, gubn2, keyb, auth, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock orders [v1_OverseasStock-001]
##############################################################################################

def order(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        ovrs_excg_cd: str,  # Overseas exchange code
        pdno: str,  # Product number
        ord_qty: str,  # Order quantity
        ovrs_ord_unpr: str,  # Overseas order price per share
        ord_dv: str,  # Order side (buy or sell)
        ctac_tlno: str,  # Contact phone number
        mgco_aptm_odno: str,  # Asset manager's designated order number
        ord_svr_dvsn_cd: str,  # Order server classification code
        ord_dvsn: str,  # Order type
        env_dv: str = "real",  # Live or paper trading mode

) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Overseas stock orders [v1_OverseasStock-001]
    Submit an overseas stock order and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        ovrs_excg_cd (str): NASD: Nasdaq, NYSE: New York, AMEX: American Stock Exchange, SEHK: Hong Kong, SHAA: Shanghai, SZAA: Shenzhen, TKSE: Japan, HASE: Hanoi, VNSE: Ho Chi Minh City
        pdno (str): Stock symbol
        ord_qty (str): Order quantity. Check the minimum order size and lot size for the overseas exchange.
        ovrs_ord_unpr (str): Price per share. Enter "0" for market orders.
        ord_dv (str): Order side (buy or sell)
        ctac_tlno (str): 
        mgco_aptm_odno (str): 
        ord_svr_dvsn_cd (str): "0"(Default)
        ord_dvsn (str): Order types by header tr_id. TTTT1002U (U.S. buy): 00 limit, 32 limit on open (LOO), 34 limit on close (LOC). TTTT1006U (U.S. sell): 00 limit, 31 market on open (MOO), 32 LOO, 33 market on close (MOC), 34 LOC. TTTS1001U (Hong Kong sell): 00 limit, 50 odd-lot limit. Paper trading IDs VTTT1002U, VTTT1001U, and VTTS1001U accept only 00. Omit this field for other tr_id values.
        env_dv (str): Trading environment (real: live, demo: paper)
        
    Returns:
        Optional[pd.DataFrame]: Overseas stock order data
        
    Example:
        >>> df = order(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     ovrs_excg_cd="NASD",
        ...     pdno="AAPL",
        ...     ord_qty="1",
        ...     ovrs_ord_unpr="145.00",
        ...     ord_dv="buy",
        ...     ctac_tlno="",
        ...     mgco_aptm_odno="",
        ...     ord_svr_dvsn_cd="0",
        ...     ord_dvsn="00",
        ...     env_dv="real"
        ... )
        >>> print(df)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '810XXXXX')")
        raise ValueError("cano is required. (e.g. '810XXXXX')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NASD')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NASD')")
    if not pdno:
        logger.error("pdno is required. (e.g. 'AAPL')")
        raise ValueError("pdno is required. (e.g. 'AAPL')")
    if not ord_qty:
        logger.error("ord_qty is required. (e.g. '1')")
        raise ValueError("ord_qty is required. (e.g. '1')")
    if not ovrs_ord_unpr:
        logger.error("ovrs_ord_unpr is required. (e.g. '145.00')")
        raise ValueError("ovrs_ord_unpr is required. (e.g. '145.00')")
    if not ord_dv:
        logger.error("ord_dv is required. (e.g. 'buy' or 'sell')")
        raise ValueError("ord_dv is required. (e.g. 'buy' or 'sell')")
    if not ord_svr_dvsn_cd:
        logger.error("ord_svr_dvsn_cd is required. (e.g. '0')")
        raise ValueError("ord_svr_dvsn_cd is required. (e.g. '0')")
    if not ord_dvsn:
        logger.error("ord_dvsn is required. (e.g. '00')")
        raise ValueError("ord_dvsn is required. (e.g. '00')")

    # Set the transaction ID by order side and exchange.
    if ord_dv == "buy":
        if ovrs_excg_cd in ("NASD", "NYSE", "AMEX"):
            tr_id = "TTTT1002U"  # US buy order [paper trading] VTTT1002U
        elif ovrs_excg_cd == "SEHK":
            tr_id = "TTTS1002U"  # Hong Kong buy order [paper trading] VTTS1002U
        elif ovrs_excg_cd == "SHAA":
            tr_id = "TTTS0202U"  # Shanghai buy order [paper trading] VTTS0202U
        elif ovrs_excg_cd == "SZAA":
            tr_id = "TTTS0305U"  # Shenzhen buy order [paper trading] VTTS0305U
        elif ovrs_excg_cd == "TKSE":
            tr_id = "TTTS0308U"  # Japan buy order [paper trading] VTTS0308U
        elif ovrs_excg_cd in ("HASE", "VNSE"):
            tr_id = "TTTS0311U"  # Vietnam (Hanoi and Ho Chi Minh City) buy order [paper trading] VTTS0311U
        else:
            logger.error(
                "ovrs_excg_cd is required. (e.g. 'NASD', 'NYSE', 'AMEX', 'SEHK', 'SHAA', 'SZAA', 'TKSE', 'HASE', 'VNSE')")
            raise ValueError(
                "ovrs_excg_cd is required. (e.g. 'NASD', 'NYSE', 'AMEX', 'SEHK', 'SHAA', 'SZAA', 'TKSE', 'HASE', 'VNSE')")
        sll_type = ""
    elif ord_dv == "sell":
        if ovrs_excg_cd in ("NASD", "NYSE", "AMEX"):
            tr_id = "TTTT1006U"  # US sell order [paper trading] VTTT1001U
        elif ovrs_excg_cd == "SEHK":
            tr_id = "TTTS1001U"  # Hong Kong sell order [paper trading] VTTS1001U
        elif ovrs_excg_cd == "SHAA":
            tr_id = "TTTS1005U"  # Shanghai sell order [paper trading] VTTS1005U
        elif ovrs_excg_cd == "SZAA":
            tr_id = "TTTS0304U"  # Shenzhen sell order [paper trading] VTTS0304U
        elif ovrs_excg_cd == "TKSE":
            tr_id = "TTTS0307U"  # Japan sell order [paper trading] VTTS0307U
        elif ovrs_excg_cd in ("HASE", "VNSE"):
            tr_id = "TTTS0310U"  # Vietnam (Hanoi and Ho Chi Minh City) sell order [paper trading] VTTS0310U
        else:
            logger.error(
                "ovrs_excg_cd is required. (e.g. 'NASD', 'NYSE', 'AMEX', 'SEHK', 'SHAA', 'SZAA', 'TKSE', 'HASE', 'VNSE')")
            raise ValueError(
                "ovrs_excg_cd is required. (e.g. 'NASD', 'NYSE', 'AMEX', 'SEHK', 'SHAA', 'SZAA', 'TKSE', 'HASE', 'VNSE')")
        sll_type = "00"
    else:
        logger.error("ord_dv is required. (e.g. 'buy' or 'sell')")
        raise ValueError("ord_dv is required. (e.g. 'buy' or 'sell')")

    # Prefix the transaction ID with V for paper trading.
    if env_dv == "demo":
        tr_id = "V" + tr_id[1:]
    elif env_dv != "real":
        logger.error("env_dv can only be 'real' or 'demo'")
        raise ValueError("env_dv can only be 'real' or 'demo'")

    api_url = "/uapi/overseas-stock/v1/trading/order"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "PDNO": pdno,
        "ORD_QTY": ord_qty,
        "OVRS_ORD_UNPR": ovrs_ord_unpr,
        "CTAC_TLNO": ctac_tlno,
        "MGCO_APTM_ODNO": mgco_aptm_odno,
        "SLL_TYPE": sll_type,
        "ORD_SVR_DVSN_CD": ord_svr_dvsn_cd,
        "ORD_DVSN": ord_dvsn,
    }

    res = ka._url_fetch(api_url=api_url,
                        ptr_id=tr_id,
                        tr_cont="",
                        params=params,
                        postFlag=True
                        )

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            dataframe = pd.DataFrame(output_data)
        else:
            dataframe = pd.DataFrame()

        logger.info("Data fetch complete.")
        return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock reserved-order submission [v1_OverseasStock-002]
##############################################################################################

def order_resv(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        ord_dv: str,  # [Required] Order side and market (usBuy: U.S. buy, usSell: U.S. sell, asia: Asian market)
        cano: str,  # [Required] Account number (e.g. 12345678)
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 01)
        pdno: str,  # [Required] Product number
        ovrs_excg_cd: str,
        # [Required] Overseas exchange code (e.g. NASD: Nasdaq, NYSE: New York, AMEX: American Stock Exchange, SEHK: Hong Kong, SHAA: Shanghai, SZAA: Shenzhen, TKSE: Japan, HASE: Hanoi, VNSE: Ho Chi Minh City)
        ft_ord_qty: str,  # [Required] FT order quantity
        ft_ord_unpr3: str,  # [Required] FT order unit price (field 3)
        sll_buy_dvsn_cd: Optional[str] = "",  # Order side code (Asia only, 01: sell, 02: buy)
        rvse_cncl_dvsn_cd: Optional[str] = "",  # Amendment or cancellation code (Asia only, 00: sell or buy)
        prdt_type_cd: Optional[str] = "",  # Product type code (Asia only)
        ord_svr_dvsn_cd: Optional[str] = "",  # Order server classification code (e.g. 0)
        rsvn_ord_rcit_dt: Optional[str] = "",  # Reserved-order submission date (Asia only)
        ord_dvsn: Optional[str] = "",  # Order type (U.S. buy and sell orders only)
        ovrs_rsvn_odno: Optional[str] = "",  # Overseas reserved-order number (Asia only)
        algo_ord_tmd_dvsn_cd: Optional[str] = ""  # Algorithmic order timing code (TWAP and VWAP orders only, fixed at 02)
) -> pd.DataFrame:
    """
    Schedule U.S. equity trades outside regular U.S. exchange hours.

    * Overseas stock trading enrollment is required. See item 3 of the overseas securities trading guide linked below.
    https://securities.koreainvestment.com/main/bond/research/_static/TF03ca010001.jsp

    POST request body keys must be uppercase.
    (EX. "CANO" : "12345678", "ACNT_PRDT_CD": "01",...)

    * See the reserved-order submission hours for each market below.

    U.S. reserved-order submission hours
    1) 10:00 to 23:20, or 10:00 to 22:20 during daylight saving time.
    2) Order submission is restricted from 16:30 until about 16:45 while the system processes settlements.
    3) Orders are sent at the regular-session open at 23:30, or 22:30 during daylight saving time.
    4) U.S. exchange hours in Korean time are 23:30 to 06:00, or 22:30 to 05:00 during daylight saving time.

    Hong Kong reserved-order submission hours
    1) Accepts orders from 09:00 to 10:20 and sends them at 10:30.
    2) Accepts orders from 10:40 to 13:50 and sends them at 14:00.

    China reserved-order submission hours
    1) Accepts orders from 09:00 to 10:20 and sends them at 10:30.
    2) Accepts orders from 10:40 to 13:50 and sends them at 14:00.

    Japan reserved-order submission hours
    1) Accepts orders from 09:10 to 12:20 and sends them at 12:30.

    Vietnam reserved-order submission hours
    1) Accepts orders from 09:00 to 11:00 and sends them at 11:15.
    2) Accepts orders from 11:20 to 14:50 and sends them at 15:00.

    * Reserved-order rules
    1) Reserved orders are valid for the current trading day.
    - Unfilled orders are canceled automatically after the U.S. market closes.
    - When the U.S. market is closed for a holiday, orders roll over to the next trading day.
    (Orders can be canceled on the U.S. Reserved Orders screen.)
    2) Submission skips buying-power and holdings checks.
    3) Reasons orders may be rejected before submission
    - Insufficient buying power to cover the purchase plus fees, including shortfalls caused by currency conversions, quote fees, or withdrawals.
    - Other buying-power shortfalls, insufficient shares to sell, or corporate actions such as changes to share certificates.
    4) Only limit orders are accepted.
    * U.S. reserved sell orders (TTTT3016U) also accept market-on-open (MOO) orders.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        ord_dv (str): [Required] Order side and market (usBuy: U.S. buy, usSell: U.S. sell, asia: Asian market)
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01)
        pdno (str): [Required] Product number
        ovrs_excg_cd (str): [Required] Overseas exchange code (e.g. NASD: Nasdaq, NYSE: New York, AMEX: American Stock Exchange, SEHK: Hong Kong, SHAA: Shanghai, SZAA: Shenzhen, TKSE: Japan, HASE: Hanoi, VNSE: Ho Chi Minh City)
        ft_ord_qty (str): [Required] FT order quantity
        ft_ord_unpr3 (str): [Required] FT order unit price (field 3)
        sll_buy_dvsn_cd (Optional[str]): Order side code (Asia only, 01: sell, 02: buy)
        rvse_cncl_dvsn_cd (Optional[str]): Amendment or cancellation code (Asia only, 00: sell or buy)
        prdt_type_cd (Optional[str]): Product type code (Asia only)
        ord_svr_dvsn_cd (Optional[str]): Order server classification code (e.g. 0)
        rsvn_ord_rcit_dt (Optional[str]): Reserved-order submission date (Asia only)
        ord_dvsn (Optional[str]): Order type (U.S. buy and sell orders only)
        ovrs_rsvn_odno (Optional[str]): Overseas reserved-order number (Asia only)
        algo_ord_tmd_dvsn_cd (Optional[str]): Algorithmic order timing code (TWAP and VWAP orders only, fixed at 02)

    Returns:
        pd.DataFrame: Overseas stock reserved-order submission result
        
    Example:
        >>> df = order_resv(env_dv="real", ord_dv="usBuy", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, pdno="TSLA", ovrs_excg_cd="NASD", ft_ord_qty="1", ft_ord_unpr3="900")
        >>> print(df)
    """

    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    if ord_dv == "":
        raise ValueError("ord_dv is required (e.g. 'usBuy', 'usSell', 'asia')")

    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '01')")

    if pdno == "":
        raise ValueError("pdno is required")

    if ovrs_excg_cd == "":
        raise ValueError(
            "ovrs_excg_cd is required (e.g. 'NASD', 'NYSE', 'AMEX', 'SEHK', 'SHAA', 'SZAA', 'TKSE', 'HASE', 'VNSE')")

    if ft_ord_qty == "":
        raise ValueError("ft_ord_qty is required")

    if ft_ord_unpr3 == "":
        raise ValueError("ft_ord_unpr3 is required")

    # Set the transaction ID.
    if env_dv == "real":
        if ord_dv == "usBuy":
            tr_id = "TTTT3014U"
        elif ord_dv == "usSell":
            tr_id = "TTTT3016U"
        elif ord_dv == "asia":
            tr_id = "TTTS3013U"
        else:
            raise ValueError("ord_dv can only be 'usBuy', 'usSell' or 'asia'")
    elif env_dv == "demo":
        if ord_dv == "usBuy":
            tr_id = "VTTT3014U"
        elif ord_dv == "usSell":
            tr_id = "VTTT3016U"
        elif ord_dv == "asia":
            tr_id = "VTTS3013U"
        else:
            raise ValueError("ord_dv can only be 'usBuy', 'usSell' or 'asia'")
    else:
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    api_url = "/uapi/overseas-stock/v1/trading/order-resv"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "PDNO": pdno,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "FT_ORD_QTY": ft_ord_qty,
        "FT_ORD_UNPR3": ft_ord_unpr3
    }

    # Add optional parameters.
    if sll_buy_dvsn_cd:
        params["SLL_BUY_DVSN_CD"] = sll_buy_dvsn_cd
    if rvse_cncl_dvsn_cd:
        params["RVSE_CNCL_DVSN_CD"] = rvse_cncl_dvsn_cd
    if prdt_type_cd:
        params["PRDT_TYPE_CD"] = prdt_type_cd
    if ord_svr_dvsn_cd:
        params["ORD_SVR_DVSN_CD"] = ord_svr_dvsn_cd
    if rsvn_ord_rcit_dt:
        params["RSVN_ORD_RCIT_DT"] = rsvn_ord_rcit_dt
    if ord_dvsn:
        params["ORD_DVSN"] = ord_dvsn
    if ovrs_rsvn_odno:
        params["OVRS_RSVN_ODNO"] = ovrs_rsvn_odno
    if algo_ord_tmd_dvsn_cd:
        params["ALGO_ORD_TMD_DVSN_CD"] = algo_ord_tmd_dvsn_cd

    res = ka._url_fetch(api_url, tr_id, "", params, postFlag=True)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output, index=[0])
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock reserved-order cancellation [v1_OverseasStock-004]
##############################################################################################

def order_resv_ccnl(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        nat_dv: str,  # [Required] Country or region (e.g. us: United States)
        cano: str,  # [Required] Account number (e.g. 12345678)
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 01)
        rsvn_ord_rcit_dt: str,  # [Required] Overseas order submission date
        ovrs_rsvn_odno: str  # [Required] Overseas reserved-order number (ODNO in the reserved-order submission response)
) -> pd.DataFrame:
    """
    Cancel a confirmed U.S. stock reserved order.
    Use the ODNO returned when the reserved order was submitted.

    * Overseas stock trading enrollment is required. See item 3 of the overseas securities trading guide linked below.
    https://securities.koreainvestment.com/main/bond/research/_static/TF03ca010001.jsp

    POST request body keys must be uppercase.
    (EX. "CANO" : "12345678", "ACNT_PRDT_CD": "01",...)
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        nat_dv (str): [Required] Country or region (e.g. us: United States)
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01)
        rsvn_ord_rcit_dt (str): [Required] Overseas order submission date
        ovrs_rsvn_odno (str): [Required] Overseas reserved-order number (ODNO in the reserved-order submission response)

    Returns:
        pd.DataFrame: Overseas stock reserved-order cancellation result
        
    Example:
        >>> df = order_resv_ccnl(env_dv="real", nat_dv="us", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, rsvn_ord_rcit_dt="20220810", ovrs_rsvn_odno="0030008244")
        >>> print(df)
    """

    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    if nat_dv == "":
        raise ValueError("nat_dv is required (e.g. 'us')")

    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '01')")

    if rsvn_ord_rcit_dt == "":
        raise ValueError("rsvn_ord_rcit_dt is required")

    if ovrs_rsvn_odno == "":
        raise ValueError("ovrs_rsvn_odno is required")

    # Set the transaction ID.
    if env_dv == "real":
        if nat_dv == "us":
            tr_id = "TTTT3017U"
        else:
            raise ValueError("nat_dv can only be 'us'")
    elif env_dv == "demo":
        if nat_dv == "us":
            tr_id = "VTTT3017U"
        else:
            raise ValueError("nat_dv can only be 'us'")
    else:
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    api_url = "/uapi/overseas-stock/v1/trading/order-resv-ccnl"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "RSVN_ORD_RCIT_DT": rsvn_ord_rcit_dt,
        "OVRS_RSVN_ODNO": ovrs_rsvn_odno
    }

    res = ka._url_fetch(api_url, tr_id, "", params, postFlag=True)

    if res.isOK():
        # Convert the output object to a DataFrame.
        current_data = pd.DataFrame([res.getBody().output])
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock reserved-order lookup [v1_OverseasStock-013]
##############################################################################################

def order_resv_list(
        nat_dv: str,  # Country classification code
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        inqr_strt_dt: str,  # Query start date
        inqr_end_dt: str,  # Query end date
        inqr_dvsn_cd: str,  # Query type code
        ovrs_excg_cd: str,  # Overseas exchange code
        prdt_type_cd: str = "",  # Product type code
        FK200: str = "",  # Pagination search context (FK200)
        NK200: str = "",  # Pagination key (NK200)
        tr_cont: str = "",  # Pagination status flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Look up reserved orders for overseas stocks.
    Paper trading is unavailable for this endpoint.

    * Overseas stock trading enrollment is required. See item 3 of the overseas securities trading guide linked below.
    https://securities.koreainvestment.com/main/bond/research/_static/TF03ca010001.jsp
    
    Args:
        nat_dv (str): [Required] Country or region code (us: United States, asia: Asia)
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01)
        inqr_strt_dt (str): [Required] Query start date (e.g. 20250101)
        inqr_end_dt (str): [Required] Query end date (e.g. 20251231)
        inqr_dvsn_cd (str): [Required] Query category (00: all, 01: regular overseas stocks, 02: fractional shares)
        ovrs_excg_cd (str): [Required] Overseas exchange code (e.g. NASD: Nasdaq, NYSE: New York, AMEX: American Stock Exchange, SEHK: Hong Kong, SHAA: Shanghai, SZAA: Shenzhen, TKSE: Japan, HASE: Hanoi, VNSE: Ho Chi Minh City)
        prdt_type_cd (str): Product type code
        FK200 (str): Pagination search context (FK200)
        NK200 (str): Pagination key (NK200)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth
        
    Returns:
        pd.DataFrame: Overseas stock reserved-order data
        
    Example:
        >>> df = order_resv_list(nat_dv="us", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, inqr_strt_dt="20250101", inqr_end_dt="20251231", inqr_dvsn_cd="00", ovrs_excg_cd="NASD")
        >>> print(df)
    """

    if nat_dv == "":
        raise ValueError("nat_dv is required (e.g. 'us' or 'asia')")

    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '01')")

    if inqr_strt_dt == "":
        raise ValueError("inqr_strt_dt is required (e.g. '20250101')")

    if inqr_end_dt == "":
        raise ValueError("inqr_end_dt is required (e.g. '20251231')")

    if inqr_dvsn_cd == "":
        raise ValueError("inqr_dvsn_cd is required (e.g. '00')")

    if ovrs_excg_cd == "":
        raise ValueError("ovrs_excg_cd is required (e.g. 'NASD')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    # Set the transaction ID.
    if nat_dv == "us":
        tr_id = "TTTT3039R"
    elif nat_dv == "asia":
        tr_id = "TTTS3014R"
    else:
        raise ValueError("nat_dv can only be 'us' or 'asia'")

    api_url = "/uapi/overseas-stock/v1/trading/order-resv-list"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "INQR_STRT_DT": inqr_strt_dt,
        "INQR_END_DT": inqr_end_dt,
        "INQR_DVSN_CD": inqr_dvsn_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "PRDT_TYPE_CD": prdt_type_cd,
        "CTX_AREA_FK200": FK200,
        "CTX_AREA_NK200": NK200
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont
        FK200 = res.getBody().ctx_area_fk200
        NK200 = res.getBody().ctx_area_nk200

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return order_resv_list(
                nat_dv, cano, acnt_prdt_cd, inqr_strt_dt, inqr_end_dt,
                inqr_dvsn_cd, ovrs_excg_cd, prdt_type_cd, FK200, NK200,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


################################################################################
# [Overseas Stocks] Orders and Accounts > Overseas stock order amendments and cancellations [v1_OverseasStock-003]
################################################################################

def order_rvsecncl(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        ovrs_excg_cd: str,  # Overseas exchange code
        pdno: str,  # Product number
        orgn_odno: str,  # Original order number
        rvse_cncl_dvsn_cd: str,  # Amendment or cancellation code
        ord_qty: str,  # Order quantity
        ovrs_ord_unpr: str,  # Overseas order price per share
        mgco_aptm_odno: str,  # Asset manager's designated order number
        ord_svr_dvsn_cd: str,  # Order server classification code
        env_dv: str = "real",  # Live or paper trading mode

) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Orders and Accounts 
    Overseas stock order amendments and cancellations [v1_OverseasStock-003]
    Amend or cancel an overseas stock order and return the response as a DataFrame.
    
    Args:
        cano (str): First eight digits of the account number (8-2 format)
        acnt_prdt_cd (str): Last two digits of the account number (8-2 format)
        ovrs_excg_cd (str): NASD: Nasdaq, NYSE: New York, AMEX: American Stock Exchange, SEHK: Hong Kong, SHAA: Shanghai, SZAA: Shenzhen, TKSE: Japan, HASE: Hanoi, VNSE: Ho Chi Minh City
        pdno (str): Product number
        orgn_odno (str): Original order number to amend or cancel. Use ODNO from the overseas stock order or open-orders response.
        rvse_cncl_dvsn_cd (str): 01: amend, 02: cancel
        ord_qty (str): Order quantity
        ovrs_ord_unpr (str): Enter "0" for cancellation orders
        mgco_aptm_odno (str): Asset manager's designated order number
        ord_svr_dvsn_cd (str): "0"(Default)
        env_dv (str): Trading environment (real: live, demo: paper)
        
    Returns:
        Optional[pd.DataFrame]: Overseas stock order amendment or cancellation data
        
    Example:
        >>> df = order_rvsecncl(
        ...     cano=trenv.my_acct,
        ...     acnt_prdt_cd=trenv.my_prod,
        ...     ovrs_excg_cd="NYSE",
        ...     pdno="BA",
        ...     orgn_odno="30135009",
        ...     rvse_cncl_dvsn_cd="01",
        ...     ord_qty="1",
        ...     ovrs_ord_unpr="226.00",
        ...     mgco_aptm_odno="",
        ...     ord_svr_dvsn_cd="0",
        ...     env_dv="real"
        ... )
        >>> print(df)
    """
    # [Required parameter validation]
    if not cano:
        logger.error("cano is required. (e.g. '810XXXXX')")
        raise ValueError("cano is required. (e.g. '810XXXXX')")
    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")
    if not ovrs_excg_cd:
        logger.error("ovrs_excg_cd is required. (e.g. 'NYSE')")
        raise ValueError("ovrs_excg_cd is required. (e.g. 'NYSE')")
    if not pdno:
        logger.error("pdno is required. (e.g. 'BA')")
        raise ValueError("pdno is required. (e.g. 'BA')")
    if not orgn_odno:
        logger.error("orgn_odno is required. (e.g. '30135009')")
        raise ValueError("orgn_odno is required. (e.g. '30135009')")
    if not rvse_cncl_dvsn_cd:
        logger.error("rvse_cncl_dvsn_cd is required. (e.g. '01')")
        raise ValueError("rvse_cncl_dvsn_cd is required. (e.g. '01')")
    if not ord_qty:
        logger.error("ord_qty is required. (e.g. '1')")
        raise ValueError("ord_qty is required. (e.g. '1')")
    if not ovrs_ord_unpr:
        logger.error("ovrs_ord_unpr is required. (e.g. '226.00')")
        raise ValueError("ovrs_ord_unpr is required. (e.g. '226.00')")

    # Set the transaction ID for live or paper trading.
    if env_dv == "real":
        tr_id = "TTTT1004U"  # Live trading transaction ID
    elif env_dv == "demo":
        tr_id = "VTTT1004U"  # Paper trading transaction ID
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    api_url = "/uapi/overseas-stock/v1/trading/order-rvsecncl"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "OVRS_EXCG_CD": ovrs_excg_cd,
        "PDNO": pdno,
        "ORGN_ODNO": orgn_odno,
        "RVSE_CNCL_DVSN_CD": rvse_cncl_dvsn_cd,
        "ORD_QTY": ord_qty,
        "OVRS_ORD_UNPR": ovrs_ord_unpr,
        "MGCO_APTM_ODNO": mgco_aptm_odno,
        "ORD_SVR_DVSN_CD": ord_svr_dvsn_cd,
    }

    res = ka._url_fetch(api_url=api_url,
                        ptr_id=tr_id,
                        tr_cont="",
                        params=params,
                        postFlag=True)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            dataframe = pd.DataFrame(output_data)
        else:
            dataframe = pd.DataFrame()

        logger.info("Data fetch complete.")
        return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock price spikes and drops [OverseasStock-038]
##############################################################################################

def price_fluct(
        excd: str,  # [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        gubn: str,  # [Required] Price movement direction (0: sharp drop, 1: sharp rise)
        minx: str,  # [Required] Lookback in minutes (0: 1, 1: 2, 2: 3, 3: 5, 4: 10, 5: 15, 6: 20, 7: 30, 8: 60, 9: 120)
        vol_rang: str,  # [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        keyb: str = "",  # NEXT KEY BUFF
        auth: str = "",  # User authorization information
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Market Analysis > Price spikes and drops [OverseasStock-038]
    Retrieve sharp price changes in overseas stocks and return the response as a DataFrame.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        gubn (str): [Required] Price movement direction (0: sharp drop, 1: sharp rise)
        minx (str): [Required] Lookback in minutes (0: 1, 1: 2, 2: 3, 3: 5, 4: 10, 5: 15, 6: 20, 7: 30, 8: 60, 9: 120)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        keyb (str): NEXT KEY BUFF
        auth (str): User authorization information
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock price spikes and drops (output1, output2)
        
    Example:
        >>> df1, df2 = price_fluct(excd="NAS", gubn="0", minx="0", vol_rang="0")
        >>> print(df1)
        >>> print(df2)
    """

    if excd == "":
        raise ValueError("excd is required (e.g. 'NAS')")

    if gubn == "":
        raise ValueError("gubn is required (e.g. '0' or '1')")

    if minx == "":
        raise ValueError("minx is required (e.g. '0')")

    if vol_rang == "":
        raise ValueError("vol_rang is required (e.g. '0')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76260000"  # Look up sharp price changes for overseas stocks.

    api_url = "/uapi/overseas-stock/v1/ranking/price-fluct"

    params = {
        "EXCD": excd,
        "GUBN": gubn,
        "MINX": minx,
        "VOL_RANG": vol_rang,
        "KEYB": keyb,
        "AUTH": auth
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        current_data1 = pd.DataFrame(res.getBody().output1, index=[0])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return price_fluct(
                excd, gubn, minx, vol_rang, keyb, auth, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock trading growth rankings [OverseasStock-045]
##############################################################################################

def trade_growth(
        excd: str,  # [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday: str,  # [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        vol_rang: str,  # [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth: str = "",  # User authorization information
        keyb: str = "",  # NEXT KEY BUFF
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes > Trading growth rankings [OverseasStock-045]
    Retrieve overseas stock trading growth rankings and return the response as a DataFrame.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday (str): [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth (str): User authorization information
        keyb (str): NEXT KEY BUFF
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Tuple of DataFrames (output1, output2)
        
    Example:
        >>> df1, df2 = trade_growth(excd="NAS", nday="0", vol_rang="0")
        >>> print(df1)
        >>> print(df2)
    """

    if excd == "":
        raise ValueError("excd is required (e.g. 'NYS')")

    if nday == "":
        raise ValueError("nday is required (e.g. '0')")

    if vol_rang == "":
        raise ValueError("vol_rang is required (e.g. '0')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76330000"  # Rank overseas stocks by trading volume growth.

    api_url = "/uapi/overseas-stock/v1/ranking/trade-growth"

    params = {
        "EXCD": excd,
        "NDAY": nday,
        "VOL_RANG": vol_rang,
        "AUTH": auth,
        "KEYB": keyb
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 as an object.
        current_data1 = pd.DataFrame([res.getBody().output1])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 as an array.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return trade_growth(
                excd, nday, vol_rang, auth, keyb, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock trading value rankings [OverseasStock-044]
##############################################################################################

def trade_pbmn(
        excd: str,  # [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday: str,  # [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        vol_rang: str,  # [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth: str = "",  # User authorization information
        keyb: str = "",  # NEXT KEY BUFF
        prc1: str = "",  # Lower bound of the current-price filter
        prc2: str = "",  # Upper bound of the current-price filter
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve overseas stock trading value rankings and return the response as a DataFrame.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday (str): [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth (str): User authorization information
        keyb (str): NEXT KEY BUFF
        prc1 (str): Lower bound of the current-price filter
        prc2 (str): Upper bound of the current-price filter
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Trading value rankings (output1, output2)
        
    Example:
        >>> df1, df2 = trade_pbmn(excd="NAS", nday="0", vol_rang="0")
        >>> print(df1)
        >>> print(df2)
    """

    if excd == "":
        raise ValueError(
            "excd is required (e.g. 'NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄')")

    if nday == "":
        raise ValueError("nday is required (e.g. '0:당일, 1:2일, 2:3일, 3:5일, 4:10일, 5:20일전, 6:30일, 7:60일, 8:120일, 9:1년')")

    if vol_rang == "":
        raise ValueError(
            "vol_rang is required (e.g. '0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None or dataframe2 is None:
            return pd.DataFrame(), pd.DataFrame()
        else:
            return dataframe1, dataframe2

    tr_id = "HHDFS76320010"  # Rank overseas stocks by trading value.

    api_url = "/uapi/overseas-stock/v1/ranking/trade-pbmn"

    params = {
        "EXCD": excd,  # Exchange name
        "NDAY": nday,  # Lookback period in days
        "VOL_RANG": vol_rang,  # Trading volume filter
        "AUTH": auth,  # User authorization information
        "KEYB": keyb,  # NEXT KEY BUFF
        "PRC1": prc1,  # Lower bound of the current-price filter
        "PRC2": prc2,  # Upper bound of the current-price filter
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 as an object.
        current_data1 = pd.DataFrame([res.getBody().output1])

        # Process output2 as an array.
        current_data2 = pd.DataFrame(res.getBody().output2)

        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont
        keyb = res.getBody().keyb if hasattr(res.getBody(), 'keyb') else ""

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return trade_pbmn(
                excd, nday, vol_rang, auth, keyb, prc1, prc2, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock turnover rankings [OverseasStock-046]
##############################################################################################

def trade_turnover(
        excd: str,  # Exchange name
        nday: str,  # Lookback interval selection in minutes
        vol_rang: str,  # Trading volume filter
        keyb: str = "",  # NEXT KEY BUFF
        auth: str = "",  # User authorization information
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Market Analysis > Turnover rankings [OverseasStock-046]
    Retrieve overseas stock turnover rankings and return the response as a DataFrame.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday (str): [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        keyb (str): NEXT KEY BUFF
        auth (str): User authorization information
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock turnover rankings (output1, output2)
        
    Example:
        >>> result1, result2 = trade_turnover(excd="SHS", nday="0", vol_rang="0")
        >>> print(result1)
        >>> print(result2)
    """

    # Validate required parameters.
    if excd == "":
        raise ValueError(
            "excd is required (e.g. 'NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄')")

    if nday == "":
        raise ValueError(
            "nday is required (e.g. '0:당일, 1:2일전, 2:3일전, 3:5일전, 4:10일전, 5:20일전, 6:30일전, 7:60일전, 8:120일전, 9:1년전')")

    if vol_rang == "":
        raise ValueError(
            "vol_rang is required (e.g. '0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상')")

    # Check the recursion depth limit.
    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76340000"  # Rank overseas stocks by turnover rate.

    api_url = "/uapi/overseas-stock/v1/ranking/trade-turnover"

    params = {
        "EXCD": excd,  # Exchange name
        "NDAY": nday,  # Lookback interval selection in minutes
        "VOL_RANG": vol_rang,  # Trading volume filter
        "KEYB": keyb,  # NEXT KEY BUFF
        "AUTH": auth  # User authorization information
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        current_data1 = pd.DataFrame([res.getBody().output1])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return trade_turnover(
                excd, nday, vol_rang, keyb, auth, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock trading volume rankings [OverseasStock-043]
##############################################################################################

def trade_vol(
        excd: str,  # Exchange name
        nday: str,  # Lookback interval selection in minutes
        vol_rang: str,  # Trading volume filter
        keyb: str = "",  # NEXT KEY BUFF
        auth: str = "",  # User authorization information
        prc1: str = "",  # Lower price filter bound
        prc2: str = "",  # Upper price filter bound
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Market Analysis > Trading volume rankings [OverseasStock-043]
    Retrieve overseas stock trading volume rankings and return the response as a DataFrame.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday (str): [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        keyb (str): NEXT KEY BUFF (ex. "")
        auth (str): User authorization information (e.g. "")
        prc1 (str): Lower bound of the price filter (e.g. "")
        prc2 (str): Upper bound of the price filter (e.g. "")
        tr_cont (str): Pagination status flag (e.g. "")
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock trading volume rankings (output1, output2)
        
    Example:
        >>> df1, df2 = trade_vol(excd="NYS", nday="0", vol_rang="0")
        >>> print(df1)
        >>> print(df2)
    """

    # Validate required parameters.
    if excd == "":
        raise ValueError(
            "excd is required (e.g. 'NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄')")

    if nday == "":
        raise ValueError(
            "nday is required (e.g. '0:당일, 1:2일전, 2:3일전, 3:5일전, 4:10일전, 5:20일전, 6:30일전, 7:60일전, 8:120일전, 9:1년전')")

    if vol_rang == "":
        raise ValueError(
            "vol_rang is required (e.g. '0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76310010"  # Rank overseas stocks by trading volume.

    api_url = "/uapi/overseas-stock/v1/ranking/trade-vol"

    params = {
        "EXCD": excd,
        "NDAY": nday,
        "VOL_RANG": vol_rang,
        "KEYB": keyb,
        "AUTH": auth,
        "PRC1": prc1,
        "PRC2": prc2
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        current_data1 = pd.DataFrame(res.getBody().output1, index=[0])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return trade_vol(
                excd, nday, vol_rang, keyb, auth, prc1, prc2, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock gainer and loser rankings [OverseasStock-041]
##############################################################################################

def updown_rate(
        excd: str,  # [Required] Exchange name
        nday: str,  # [Required] Lookback period in days
        gubn: str,  # [Required] Price gain or loss classification
        vol_rang: str,  # [Required] Trading volume filter
        auth: str = "",  # User authorization information
        keyb: str = "",  # NEXT KEY BUFF
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve overseas stock gainer or loser rankings.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday (str): [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        gubn (str): [Required] Price change direction (0: decline, 1: gain)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth (str): User authorization information
        keyb (str): NEXT KEY BUFF
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Gainer or loser rankings
        
    Example:
        >>> df1, df2 = updown_rate(excd="NYS", nday="0", gubn="1", vol_rang="0")
        >>> print(df1)
        >>> print(df2)
    """

    # Validate required parameters.
    if excd == "":
        raise ValueError(
            "excd is required (e.g. 'NYS:뉴욕, NAS:나스닥, AMS:아멕스, HKS:홍콩, SHS:상해, SZS:심천, HSX:호치민, HNX:하노이, TSE:도쿄')")

    if nday == "":
        raise ValueError("nday is required (e.g. '0:당일, 1:2일, 2:3일, 3:5일, 4:10일, 5:20일전, 6:30일, 7:60일, 8:120일, 9:1년')")

    if gubn == "":
        raise ValueError("gubn is required (e.g. '0:하락율, 1:상승율')")

    if vol_rang == "":
        raise ValueError(
            "vol_rang is required (e.g. '0:전체, 1:1백주이상, 2:1천주이상, 3:1만주이상, 4:10만주이상, 5:100만주이상, 6:1000만주이상')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None and dataframe2 is None:
            return pd.DataFrame(), pd.DataFrame()
        else:
            return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "HHDFS76290000"

    api_url = "/uapi/overseas-stock/v1/ranking/updown-rate"

    params = {
        "EXCD": excd,
        "NDAY": nday,
        "GUBN": gubn,
        "VOL_RANG": vol_rang,
        "AUTH": auth,
        "KEYB": keyb
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        current_data1 = pd.DataFrame([res.getBody().output1])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return updown_rate(
                excd, nday, gubn, vol_rang, auth, keyb, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock buy execution strength rankings [OverseasStock-040]
##############################################################################################

def volume_power(
        excd: str,  # [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday: str,  # [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        vol_rang: str,  # [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth: str = "",  # User authorization information
        keyb: str = "",  # NEXT KEY BUFF
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Market Analysis > Buy execution strength rankings [OverseasStock-040]
    
    Retrieve overseas stocks ranked by buy execution strength.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        nday (str): [Required] Lookback period (0: today, 1: 2 days, 2: 3 days, 3: 5 days, 4: 10 days, 5: 20 days, 6: 30 days, 7: 60 days, 8: 120 days, 9: 1 year)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth (str): User authorization information
        keyb (str): NEXT KEY BUFF
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> df1, df2 = volume_power(excd="HKS", nday="0", vol_rang="0")
        >>> print(df1)
        >>> print(df2)
    """

    if excd == "":
        raise ValueError("excd is required (e.g. 'HKS')")

    if nday == "":
        raise ValueError("nday is required (e.g. '0')")

    if vol_rang == "":
        raise ValueError("vol_rang is required (e.g. '0')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76280000"

    api_url = "/uapi/overseas-stock/v1/ranking/volume-power"

    params = {
        "EXCD": excd,
        "NDAY": nday,
        "VOL_RANG": vol_rang,
        "AUTH": auth,
        "KEYB": keyb
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 as an object.
        current_data1 = pd.DataFrame([res.getBody().output1])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 as an array.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return volume_power(
                excd, nday, vol_rang, auth, keyb, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock volume surges [OverseasStock-039]
##############################################################################################

def volume_surge(
        excd: str,  # [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        minx: str,  # [Required] Lookback in minutes (0: 1, 1: 2, 2: 3, 3: 5, 4: 10, 5: 15, 6: 20, 7: 30, 8: 60, 9: 120)
        vol_rang: str,  # [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        keyb: str = "",  # NEXT KEY BUFF
        auth: str = "",  # User authorization information
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Market Analysis > Volume surges [OverseasStock-039]
    Retrieve volume surges in overseas stocks.
    
    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        minx (str): [Required] Lookback in minutes (0: 1, 1: 2, 2: 3, 3: 5, 4: 10, 5: 15, 6: 20, 7: 30, 8: 60, 9: 120)
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        keyb (str): NEXT KEY BUFF
        auth (str): User authorization information
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> df1, df2 = volume_surge(excd="NYS", minx="0", vol_rang="0")
        >>> print(df1)
        >>> print(df2)
    """

    if excd == "":
        raise ValueError("excd is required (e.g. 'NYS')")

    if minx == "":
        raise ValueError("minx is required (e.g. '0')")

    if vol_rang == "":
        raise ValueError("vol_rang is required (e.g. '0')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76270000"  # Look up overseas stocks with surging volume.

    api_url = "/uapi/overseas-stock/v1/ranking/volume-surge"

    params = {
        "EXCD": excd,  # Exchange name
        "MINX": minx,  # Lookback interval selection in minutes
        "VOL_RANG": vol_rang,  # Trading volume filter
        "KEYB": keyb,  # NEXT KEY BUFF
        "AUTH": auth  # User authorization information
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        current_data1 = pd.DataFrame(res.getBody().output1, index=[0])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return volume_surge(
                excd, minx, vol_rang, keyb, auth, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > International breaking news headlines [OverseasStock-055]
##############################################################################################

def brknews_title(
        fid_news_ofer_entp_code: str,  # [Required] News provider code (e.g. 0 for all providers)
        fid_cond_scr_div_code: str,  # [Required] Screen condition classification code (e.g. 11801)
        fid_cond_mrkt_cls_code: str = "",  # Market condition classification code
        fid_input_iscd: str = "",  # Stock symbol filter
        fid_titl_cntt: str = "",  # Headline text
        fid_input_date_1: str = "",  # Date input 1
        fid_input_hour_1: str = "",  # Time input 1
        fid_rank_sort_cls_code: str = "",  # Ranking sort code
        fid_input_srno: str = ""  # Sequence number
) -> pd.DataFrame:
    """
    Retrieve international breaking news headlines.
    This API corresponds to screen [7704], International Breaking News, in Korea Investment Securities eFriend Plus HTS.

    Returns up to 100 results.

    Args:
        fid_news_ofer_entp_code (str): [Required] News provider code (e.g. 0 for all providers)
        fid_cond_scr_div_code (str): [Required] Screen condition classification code (e.g. 11801)
        fid_cond_mrkt_cls_code (str): Market condition classification code
        fid_input_iscd (str): Stock symbol filter
        fid_titl_cntt (str): Headline text
        fid_input_date_1 (str): Date input 1
        fid_input_hour_1 (str): Time input 1
        fid_rank_sort_cls_code (str): Ranking sort code
        fid_input_srno (str): Sequence number

    Returns:
        pd.DataFrame: International breaking news headlines

    Example:
        >>> df = brknews_title("0", "11801")
        >>> print(df)
    """

    if fid_news_ofer_entp_code == "":
        raise ValueError("fid_news_ofer_entp_code is required (e.g. '0')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '11801')")

    tr_id = "FHKST01011801"

    api_url = "/uapi/overseas-price/v1/quotations/brknews-title"

    params = {
        "FID_NEWS_OFER_ENTP_CODE": fid_news_ofer_entp_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_COND_MRKT_CLS_CODE": fid_cond_mrkt_cls_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_TITL_CNTT": fid_titl_cntt,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_HOUR_1": fid_input_hour_1,
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,
        "FID_INPUT_SRNO": fid_input_srno
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        return pd.DataFrame(res.getBody().output)
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stocks eligible as loan collateral [OverseasStock-051]
##############################################################################################

def colable_by_company(
        pdno: str,  # Product number
        natn_cd: str,  # Country code
        inqr_sqn_dvsn: str,  # Query sort order
        prdt_type_cd: str = "",  # Product type code
        inqr_strt_dt: str = "",  # Query start date
        inqr_end_dt: str = "",  # Query end date
        inqr_dvsn: str = "",  # Query category
        rt_dvsn_cd: str = "",  # Ratio classification code
        rt: str = "",  # Ratio
        loan_psbl_yn: str = "",  # Loan eligibility
        FK100: str = "",  # Pagination search context (FK100)
        NK100: str = "",  # Pagination key (NK100)
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Look up overseas stocks eligible as collateral for Korea Investment Securities loans.
    This API corresponds to screen [0497], Overseas Stocks Eligible as Loan Collateral, in Korea Investment Securities eFriend Plus HTS.

    Returns up to 20 results per call with no pagination. Set PDNO to the target stock symbol for a single-stock lookup.

    Args:
        pdno (str): [Required] Product number (e.g. AMD)
        natn_cd (str): [Required] Country code (840: United States, 344: Hong Kong, 156: China)
        inqr_sqn_dvsn (str): [Required] Sort order (01: by name, 02: by code)
        prdt_type_cd (str): Product type code
        inqr_strt_dt (str): Query start date
        inqr_end_dt (str): Query end date
        inqr_dvsn (str): Query category
        rt_dvsn_cd (str): Ratio classification code
        rt (str): Ratio
        loan_psbl_yn (str): Loan eligibility
        FK100 (str): Pagination search context (FK100)
        NK100 (str): Pagination key (NK100)
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2

    Example:
        >>> df1, df2 = colable_by_company(pdno="AMD", natn_cd="840", inqr_sqn_dvsn="01")
        >>> print(df1)  # Data from output1
        >>> print(df2)  # Data from output2
    """

    # Validate required parameters.
    if pdno == "":
        raise ValueError("pdno is required (e.g. 'AMD')")

    if natn_cd == "":
        raise ValueError("natn_cd is required (e.g. '840:미국,344:홍콩,156:중국')")

    if inqr_sqn_dvsn == "":
        raise ValueError("inqr_sqn_dvsn is required (e.g. '01:이름순,02:코드순')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "CTLN4050R"

    api_url = "/uapi/overseas-price/v1/quotations/colable-by-company"

    params = {
        "PDNO": pdno,
        "NATN_CD": natn_cd,
        "INQR_SQN_DVSN": inqr_sqn_dvsn,
        "PRDT_TYPE_CD": prdt_type_cd,
        "INQR_STRT_DT": inqr_strt_dt,
        "INQR_END_DT": inqr_end_dt,
        "INQR_DVSN": inqr_dvsn,
        "RT_DVSN_CD": rt_dvsn_cd,
        "RT": rt,
        "LOAN_PSBL_YN": loan_psbl_yn,
        "CTX_AREA_FK100": FK100,
        "CTX_AREA_NK100": NK100
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 as an array.
        current_data1 = pd.DataFrame(res.getBody().output1)
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 as an object.
        current_data2 = pd.DataFrame([res.getBody().output2])
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return colable_by_company(
                pdno, natn_cd, inqr_sqn_dvsn, prdt_type_cd, inqr_strt_dt, inqr_end_dt,
                inqr_dvsn, rt_dvsn_cd, rt, loan_psbl_yn, FK100, NK100, "N",
                dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2


##############################################################################################
# [Overseas Stocks] Basic Quotes > Overseas settlement dates [OverseasStock-017]
##############################################################################################

def countries_holiday(
        trad_dt: str,  # Reference date
        NK: str = "",  # Pagination key
        FK: str = "",  # Pagination search criteria
        tr_cont: str = "",  # Pagination status flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Overseas settlement dates [OverseasStock-017]
    Retrieve overseas settlement dates and return the response as a DataFrame.

    Args:
        trad_dt (str): Reference date (YYYYMMDD)
        ctx_area_nk (str): Leave blank
        ctx_area_fk (str): Leave blank
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Optional[pd.DataFrame]: Overseas settlement dates

    Example:
        >>> df = countries_holiday("20250131", "", "")
        >>> print(df)
    """
    # Validate required parameters.
    if not trad_dt:
        logger.error("trad_dt is required. (e.g. '20250131')")
        raise ValueError("trad_dt is required. (e.g. '20250131')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "CTOS5011R"

    api_url = "/uapi/overseas-stock/v1/quotations/countries-holiday"

    params = {
        "TRAD_DT": trad_dt,
        "CTX_AREA_NK": NK,
        "CTX_AREA_FK": FK,
    }

    # Call the API.
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge the DataFrames.
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check whether more results are available.
        tr_cont = res.getHeader().tr_cont
        NK = res.getBody().ctx_area_nk
        FK = res.getBody().ctx_area_fk

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return countries_holiday(
                trad_dt,
                NK,
                FK,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Overseas stock historical prices [v1_OverseasStock-010]
##############################################################################################

def dailyprice(
        auth: str,  # User authorization information
        excd: str,  # Exchange code
        symb: str,  # Stock symbol
        gubn: str,  # Daily, weekly, or monthly period
        bymd: str,  # Query reference date
        modp: str,  # Whether to use adjusted prices
        env_dv: str = "real",  # Live or paper trading mode
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Overseas stock historical prices [v1_OverseasStock-010]
    Retrieve historical prices for overseas stocks and return the response as a DataFrame.

    Args:
        auth (str): User authorization information (e.g. "")
        excd (str): Exchange code (e.g. "NAS")
        symb (str): Stock symbol (e.g. "TSLA")
        gubn (str): Interval code for daily, weekly, or monthly data (e.g. "0")
        bymd (str): Query reference date in YYYYMMDD format (e.g. "20230101")
        modp (str): Whether to adjust historical prices (e.g. "0")
        env_dv (str): Trading environment (real: live, demo: paper)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock historical prices

    Example:
        >>> df1, df2 = dailyprice("auth_token", "NAS", "TSLA", "0", "20230101", "0", "")
        >>> print(df1)
        >>> print(df2)
    """
    # Configure logging.
    logger = logging.getLogger(__name__)

    # Validate required parameters.
    if not excd:
        logger.error("excd is required. (e.g. 'NAS')")
        raise ValueError("excd is required. (e.g. 'NAS')")
    if not symb:
        logger.error("symb is required. (e.g. 'TSLA')")
        raise ValueError("symb is required. (e.g. 'TSLA')")
    if not gubn:
        logger.error("gubn is required. (e.g. '0')")
        raise ValueError("gubn is required. (e.g. '0')")
    if not modp:
        logger.error("modp is required. (e.g. '0')")
        raise ValueError("modp is required. (e.g. '0')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    # Set the transaction ID for live or paper trading.
    if env_dv == "real" or env_dv == "demo":
        tr_id = "HHDFS76240000"  # Transaction ID shared by live and paper trading
    else:
        logger.error("env_dv can only be 'real' or 'demo'")
        raise ValueError("env_dv can only be 'real' or 'demo'")

    api_url = "/uapi/overseas-price/v1/quotations/dailyprice"

    params = {
        "AUTH": auth,
        "EXCD": excd,
        "SYMB": symb,
        "GUBN": gubn,
        "BYMD": bymd,
        "MODP": modp,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()
        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()
        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return dailyprice(
                auth,
                excd,
                symb,
                gubn,
                bymd,
                modp,
                env_dv,
                dataframe1,
                dataframe2,
                "N",
                depth + 1,
                max_depth
            )

        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Overseas stock industry codes [OverseasStock-049]
##############################################################################################

def industry_price(
        excd: str,  # [Required] Exchange name
        auth: str = "",  # User authorization information
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Look up industry codes for overseas stocks.

    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        auth (str): User authorization information
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2

    Example:
        >>> df1, df2 = industry_price(excd="NAS")
        >>> print(df1, df2)
    """

    if excd == "":
        raise ValueError("excd is required (e.g. 'NYS', 'NAS', 'AMS', 'HKS', 'SHS', 'SZS', 'HSX', 'HNX', 'TSE')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76370100"

    api_url = "/uapi/overseas-price/v1/quotations/industry-price"

    params = {
        "EXCD": excd,
        "AUTH": auth
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 as an object.
        current_data1 = pd.DataFrame([res.getBody().output1])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 as an array.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return industry_price(
                excd, auth, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Overseas stock quotes by industry [OverseasStock-048]
##############################################################################################

def industry_theme(
        excd: str,  # [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        icod: str,  # [Required] Industry code
        vol_rang: str,  # [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth: str = "",  # User authorization information
        keyb: str = "",  # NEXT KEY BUFF
        tr_cont: str = "",  # Pagination status flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Look up overseas stock quotes by industry.

    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        icod (str): [Required] Industry code
        vol_rang (str): [Required] Trading volume filter (0: all, 1: at least 100 shares, 2: 1,000, 3: 10,000, 4: 100,000, 5: 1 million, 6: 10 million)
        auth (str): User authorization information
        keyb (str): NEXT KEY BUFF
        tr_cont (str): Pagination status flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2

    Example:
        >>> df1, df2 = industry_theme(excd="NAS", icod="010", vol_rang="0")
        >>> print(df1)
        >>> print(df2)
    """

    if excd == "":
        raise ValueError("excd is required (e.g. 'NAS')")

    if icod == "":
        raise ValueError("icod is required")

    if vol_rang == "":
        raise ValueError("vol_rang is required (e.g. '0')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "HHDFS76370000"

    api_url = "/uapi/overseas-price/v1/quotations/industry-theme"

    params = {
        "EXCD": excd,
        "ICOD": icod,
        "VOL_RANG": vol_rang,
        "AUTH": auth,
        "KEYB": keyb
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 data.
        current_data1 = pd.DataFrame(res.getBody().output1, index=[0])
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 data.
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return industry_theme(
                excd, icod, vol_rang, auth, keyb, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Overseas stock current quote and top of book [OverseasStock-033]
##############################################################################################

def inquire_asking_price(
        auth: str,  # User authorization information
        excd: str,  # Exchange code
        symb: str,  # Stock symbol
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        dataframe3: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output3
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Overseas stock current quote and top of book [OverseasStock-033]
    Retrieve the current quote and best bid and ask for overseas stocks, and return the response as a DataFrame.

    Args:
        auth (str): User authorization information
        excd (str): Exchange code (e.g. NYS, NAS, AMS)
        symb (str): Stock symbol (e.g. TSLA)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        dataframe3 (Optional[pd.DataFrame]): Accumulated DataFrame for output3
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]: Overseas stock current price and best bid and ask

    Example:
        >>> df1, df2, df3 = inquire_asking_price(auth="your_auth_token", excd="NAS", symb="TSLA")
        >>> print(df1)
        >>> print(df2)
        >>> print(df3)
    """
    # [Required parameter validation]
    if not excd:
        logger.error("excd is required. (e.g. 'NAS')")
        raise ValueError("excd is required. (e.g. 'NAS')")
    if not symb:
        logger.error("symb is required. (e.g. 'TSLA')")
        raise ValueError("symb is required. (e.g. 'TSLA')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame(), dataframe3 if dataframe3 is not None else pd.DataFrame()

    tr_id = "HHDFS76200100"

    api_url = "/uapi/overseas-price/v1/quotations/inquire-asking-price"

    params = {
        "AUTH": auth,
        "EXCD": excd,
        "SYMB": symb,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()

        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()

        # Process output3.
        if hasattr(res.getBody(), 'output3'):
            output_data = res.getBody().output3
            if output_data:
                if isinstance(output_data, list):
                    current_data3 = pd.DataFrame(output_data)
                else:
                    current_data3 = pd.DataFrame([output_data])

                if dataframe3 is not None:
                    dataframe3 = pd.concat([dataframe3, current_data3], ignore_index=True)
                else:
                    dataframe3 = current_data3
            else:
                if dataframe3 is None:
                    dataframe3 = pd.DataFrame()
        else:
            if dataframe3 is None:
                dataframe3 = pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_asking_price(
                auth,
                excd,
                symb,
                "N", dataframe1, dataframe2, dataframe3, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2, dataframe3
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Overseas stock intraday trade history [OverseasStock-037]
##############################################################################################

def quot_inquire_ccnl(
        excd: str,  # [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        tday: str,  # [Required] Trading day (0: previous day, 1: current day)
        symb: str,  # [Required] Stock symbol (e.g. an overseas stock symbol)
        auth: str = "",  # User authorization information
        keyb: str = "",  # NEXT KEY BUFF
        tr_cont: str = "",  # Pagination status flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Retrieve the intraday trade history for overseas stocks.

    Args:
        excd (str): [Required] Exchange code (e.g. NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo)
        tday (str): [Required] Trading day (0: previous day, 1: current day)
        symb (str): [Required] Stock symbol (e.g. an overseas stock symbol)
        auth (str): User authorization information
        keyb (str): NEXT KEY BUFF
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Overseas stock intraday trade history

    Example:
        >>> df = quot_inquire_ccnl(excd="NAS", tday="0", symb="TSLA")
        >>> print(df)
    """

    if excd == "":
        raise ValueError("excd is required (e.g. 'NAS')")

    if tday == "":
        raise ValueError("tday is required (e.g. '0' or '1')")

    if symb == "":
        raise ValueError("symb is required (e.g. 'TSLA')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "HHDFS76200300"

    api_url = "/uapi/overseas-price/v1/quotations/inquire-ccnl"

    params = {
        "EXCD": excd,
        "TDAY": tday,
        "SYMB": symb,
        "AUTH": auth,
        "KEYB": keyb
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output1)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont
        keyb = res.getBody().keyb if hasattr(res.getBody(), 'keyb') else ""

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return quot_inquire_ccnl(
                excd, tday, symb, auth, keyb, "N", dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Historical prices for overseas stocks, indexes, and exchange rates [v1_OverseasStock-012]
##############################################################################################

def inquire_daily_chartprice(
        fid_cond_mrkt_div_code: str,  # FID market classification code
        fid_input_iscd: str,  # FID security symbol
        fid_input_date_1: str,  # FID start date
        fid_input_date_2: str,  # FID end date
        fid_period_div_code: str,  # FID period classification code
        env_dv: str = "real",  # Live or paper trading mode
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Historical prices for overseas stocks, indexes, and exchange rates (daily, weekly, monthly, yearly) [v1_OverseasStock-012]
    Retrieve historical prices for overseas stocks, indexes, and exchange rates at daily, weekly, monthly, or yearly intervals, and return the response as a DataFrame.

    Args:
        fid_cond_mrkt_div_code (str): N: overseas index, X: exchange rate, I: government bonds, S: gold futures
        fid_input_iscd (str): Stock symbol. See the overseas stock master codes in Forum > FAQ > Download Stock Information (Overseas) > Overseas Indexes. This API covers only Dow 30, Nasdaq 100, and S&P 500 constituents for U.S. equities. Use the overseas stock historical prices API for other U.S. stocks.
        fid_input_date_1 (str): Start date (YYYYMMDD)
        fid_input_date_2 (str): End date (YYYYMMDD)
        fid_period_div_code (str): D: daily, W: weekly, M: monthly, Y: yearly
        env_dv (str): Trading environment (real: live, demo: paper)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Historical prices for overseas stocks, indexes, and exchange rates (daily, weekly, monthly, yearly)

    Example:
        >>> df1, df2 = inquire_daily_chartprice(
        ...     fid_cond_mrkt_div_code="N",
        ...     fid_input_iscd=".DJI",
        ...     fid_input_date_1="20220401",
        ...     fid_input_date_2="20220613",
        ...     fid_period_div_code="D",
        ...     env_dv="real"
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    # [Required parameter validation]
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'N')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'N')")
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '.DJI')")
        raise ValueError("fid_input_iscd is required. (e.g. '.DJI')")
    if not fid_input_date_1:
        logger.error("fid_input_date_1 is required. (e.g. '20220401')")
        raise ValueError("fid_input_date_1 is required. (e.g. '20220401')")
    if not fid_input_date_2:
        logger.error("fid_input_date_2 is required. (e.g. '20220613')")
        raise ValueError("fid_input_date_2 is required. (e.g. '20220613')")
    if not fid_period_div_code:
        logger.error("fid_period_div_code is required. (e.g. 'D')")
        raise ValueError("fid_period_div_code is required. (e.g. 'D')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    # Set the transaction ID for live or paper trading.
    if env_dv == "real" or env_dv == "demo":
        tr_id = "FHKST03030100"  # Live trading transaction ID
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    api_url = "/uapi/overseas-price/v1/quotations/inquire-daily-chartprice"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2,
        "FID_PERIOD_DIV_CODE": fid_period_div_code,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()
        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()
        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_daily_chartprice(
                fid_cond_mrkt_div_code,
                fid_input_iscd,
                fid_input_date_1,
                fid_input_date_2,
                fid_period_div_code,
                env_dv,
                "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock screener [v1_OverseasStock-015]
##############################################################################################

def inquire_search(
        auth: str,  # User authorization information
        excd: str,  # Exchange code
        co_yn_pricecur: str,  # Current price filter
        co_st_pricecur: str,  # Minimum current price
        co_en_pricecur: str,  # Maximum current price
        co_yn_rate: str,  # Price change percentage filter
        co_st_rate: str,  # Minimum price change percentage
        co_en_rate: str,  # Maximum price change percentage
        co_yn_valx: str,  # Market capitalization filter
        co_st_valx: str,  # Minimum market capitalization
        co_en_valx: str,  # Maximum market capitalization
        co_yn_shar: str,  # Shares outstanding filter
        co_st_shar: str,  # Minimum shares outstanding
        co_en_shar: str,  # Maximum shares outstanding
        co_yn_volume: str,  # Trading volume filter
        co_st_volume: str,  # Minimum trading volume
        co_en_volume: str,  # Maximum trading volume
        co_yn_amt: str,  # Trading value filter
        co_st_amt: str,  # Minimum trading value
        co_en_amt: str,  # Maximum trading value
        co_yn_eps: str,  # Earnings per share (EPS) filter
        co_st_eps: str,  # Minimum EPS
        co_en_eps: str,  # Maximum EPS
        co_yn_per: str,  # Price-to-earnings ratio (P/E) filter
        co_st_per: str,  # Minimum P/E ratio
        co_en_per: str,  # Maximum P/E ratio
        keyb: str,  # NEXT KEY BUFF
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Overseas stock screener [v1_OverseasStock-015]
    Screen overseas stocks by specified conditions and return the response as a DataFrame.

    Args:
        auth (str): Set to "" (blank)
        excd (str): NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo
        co_yn_pricecur (str): Set to 1 to apply the filter. Optional when the filter is inactive.
        co_st_pricecur (str): Unit: local currency (JPY, USD, HKD, CNY, VND)
        co_en_pricecur (str): Unit: local currency (JPY, USD, HKD, CNY, VND)
        co_yn_rate (str): Set to 1 to apply the filter. Optional when the filter is inactive.
        co_st_rate (str): %
        co_en_rate (str): %
        co_yn_valx (str): Set to 1 to apply the filter. Optional when the filter is inactive.
        co_st_valx (str): Unit: thousands
        co_en_valx (str): Unit: thousands
        co_yn_shar (str): Set to 1 to apply the filter. Optional when the filter is inactive.
        co_st_shar (str): Unit: thousands
        co_en_shar (str): Unit: thousands
        co_yn_volume (str): Set to 1 to apply the filter. Optional when the filter is inactive.
        co_st_volume (str): Unit: shares
        co_en_volume (str): Unit: shares
        co_yn_amt (str): Set to 1 to apply the filter. Optional when the filter is inactive.
        co_st_amt (str): Unit: thousands
        co_en_amt (str): Unit: thousands
        co_yn_eps (str): Set to 1 to apply the filter. Optional when the filter is inactive.
        co_st_eps (str):
        co_en_eps (str):
        co_yn_per (str): Set to 1 to apply the filter. Optional when the filter is inactive.
        co_st_per (str):
        co_en_per (str):
        keyb (str): Enter "" (blank)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock screen results

    Example:
        >>> df1, df2 = inquire_search(
        ...     auth="", excd="NAS", co_yn_pricecur="1", co_st_pricecur="160", co_en_pricecur="161",
        ...     co_yn_rate="", co_st_rate="", co_en_rate="", co_yn_valx="", co_st_valx="", co_en_valx="",
        ...     co_yn_shar="", co_st_shar="", co_en_shar="", co_yn_volume="", co_st_volume="", co_en_volume="",
        ...     co_yn_amt="", co_st_amt="", co_en_amt="", co_yn_eps="", co_st_eps="", co_en_eps="",
        ...     co_yn_per="", co_st_per="", co_en_per="", keyb=""
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    # [Required parameter validation]
    if not excd:
        logger.error("excd is required. (e.g. 'NAS')")
        raise ValueError("excd is required. (e.g. 'NAS')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "HHDFS76410000"

    api_url = "/uapi/overseas-price/v1/quotations/inquire-search"

    params = {
        "AUTH": auth,
        "EXCD": excd,
        "CO_YN_PRICECUR": co_yn_pricecur,
        "CO_ST_PRICECUR": co_st_pricecur,
        "CO_EN_PRICECUR": co_en_pricecur,
        "CO_YN_RATE": co_yn_rate,
        "CO_ST_RATE": co_st_rate,
        "CO_EN_RATE": co_en_rate,
        "CO_YN_VALX": co_yn_valx,
        "CO_ST_VALX": co_st_valx,
        "CO_EN_VALX": co_en_valx,
        "CO_YN_SHAR": co_yn_shar,
        "CO_ST_SHAR": co_st_shar,
        "CO_EN_SHAR": co_en_shar,
        "CO_YN_VOLUME": co_yn_volume,
        "CO_ST_VOLUME": co_st_volume,
        "CO_EN_VOLUME": co_en_volume,
        "CO_YN_AMT": co_yn_amt,
        "CO_ST_AMT": co_st_amt,
        "CO_EN_AMT": co_en_amt,
        "CO_YN_EPS": co_yn_eps,
        "CO_ST_EPS": co_st_eps,
        "CO_EN_EPS": co_en_eps,
        "CO_YN_PER": co_yn_per,
        "CO_ST_PER": co_st_per,
        "CO_EN_PER": co_en_per,
        "KEYB": keyb,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()
        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 may be an object and output2 may be an array.
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating the DataFrame.
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()
        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_search(
                auth,
                excd,
                co_yn_pricecur,
                co_st_pricecur,
                co_en_pricecur,
                co_yn_rate,
                co_st_rate,
                co_en_rate,
                co_yn_valx,
                co_st_valx,
                co_en_valx,
                co_yn_shar,
                co_st_shar,
                co_en_shar,
                co_yn_volume,
                co_st_volume,
                co_en_volume,
                co_yn_amt,
                co_st_amt,
                co_en_amt,
                co_yn_eps,
                co_st_eps,
                co_en_eps,
                co_yn_per,
                co_st_per,
                co_en_per,
                keyb,
                "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Overseas index minute bars [v1_OverseasStock-031]
##############################################################################################

def inquire_time_indexchartprice(
        fid_cond_mrkt_div_code: str,  # Market classification code
        fid_input_iscd: str,  # Security symbol
        fid_hour_cls_code: str,  # Time classification code
        fid_pw_data_incu_yn: str,  # Whether to include historical data
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Overseas index minute bars [v1_OverseasStock-031]
    Retrieve minute bars for overseas indexes and return the response as a DataFrame.

    Args:
        fid_cond_mrkt_div_code (str): N: overseas index, X: exchange rate, KX: KRW exchange rate
        fid_input_iscd (str): Stock symbol (e.g. TSLA)
        fid_hour_cls_code (str): 0: regular session, 1: extended hours
        fid_pw_data_incu_yn (str): Y/N
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas index minute bars

    Example:
        >>> df1, df2 = inquire_time_indexchartprice(
        ...     fid_cond_mrkt_div_code="N",
        ...     fid_input_iscd="SPX",
        ...     fid_hour_cls_code="0",
        ...     fid_pw_data_incu_yn="Y"
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    # [Required parameter validation]
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'N')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'N')")
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. 'SPX')")
        raise ValueError("fid_input_iscd is required. (e.g. 'SPX')")
    if not fid_hour_cls_code:
        logger.error("fid_hour_cls_code is required. (e.g. '0')")
        raise ValueError("fid_hour_cls_code is required. (e.g. '0')")
    if not fid_pw_data_incu_yn:
        logger.error("fid_pw_data_incu_yn is required. (e.g. 'Y')")
        raise ValueError("fid_pw_data_incu_yn is required. (e.g. 'Y')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHKST03030200"

    api_url = "/uapi/overseas-price/v1/quotations/inquire-time-indexchartprice"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_HOUR_CLS_CODE": fid_hour_cls_code,
        "FID_PW_DATA_INCU_YN": fid_pw_data_incu_yn,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()

        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_time_indexchartprice(
                fid_cond_mrkt_div_code,
                fid_input_iscd,
                fid_hour_cls_code,
                fid_pw_data_incu_yn,
                "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Overseas stock minute bars [v1_OverseasStock-030]
##############################################################################################

def inquire_time_itemchartprice(
        auth: str,  # User authorization information
        excd: str,  # Exchange code
        symb: str,  # Stock symbol
        nmin: str,  # Interval in minutes
        pinc: str,  # Whether to include the prior day
        next: str,  # Whether to request the next page
        nrec: str,  # Requested number of records
        fill: str,  # Whether to fill intervals without trades
        keyb: str,  # NEXT KEY BUFF
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Overseas stock minute bars [v1_OverseasStock-030]
    Retrieve minute bars for overseas stocks and return the response as a DataFrame.

    Args:
        auth (str): Enter "" (blank)
        excd (str): NYS: New York, NAS: Nasdaq, AMS: American Stock Exchange, HKS: Hong Kong, SHS: Shanghai, SZS: Shenzhen, HSX: Ho Chi Minh City, HNX: Hanoi, TSE: Tokyo. Daytime sessions offer at most one day of minute bars. Daytime exchange codes: BAY: New York, BAQ: Nasdaq, BAA: American Stock Exchange.
        symb (str): Stock symbol (e.g. TSLA)
        nmin (str): Bar interval in minutes (1: one-minute bars, 2: two-minute bars, ...)
        pinc (str): 0: today only, 1: include previous day. Use "1" when requesting the next page.
        next (str): Enter "" (blank) for the first query and "1" for subsequent pages.
        nrec (str): Number of requested records (maximum 120)
        fill (str): Enter "" (blank)
        keyb (str): Enter "" (blank) for the first query. For subsequent pages, use the last bar in the previous response and enter a timestamp one or N minutes earlier (YYYYMMDDHHMMSS, e.g. 20241014140100).
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination status flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Overseas stock minute bars

    Example:
        >>> df1, df2 = inquire_time_itemchartprice(
        ...     auth="", excd="NAS", symb="TSLA", nmin="5", pinc="1", next="1", nrec="120", fill="", keyb=""
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    # [Required parameter validation]
    if not excd:
        logger.error("excd is required. (e.g. 'NAS')")
        raise ValueError("excd is required. (e.g. 'NAS')")
    if not symb:
        logger.error("symb is required. (e.g. 'TSLA')")
        raise ValueError("symb is required. (e.g. 'TSLA')")
    if not nmin:
        logger.error("nmin is required. (e.g. '5')")
        raise ValueError("nmin is required. (e.g. '5')")
    if not pinc:
        logger.error("pinc is required. (e.g. '1')")
        raise ValueError("pinc is required. (e.g. '1')")
    if not nrec or int(nrec) > 120:
        logger.error("nrec is required. (e.g. '120', 최대120개)")
        raise ValueError("nrec is required. (e.g. '120', 최대120개)")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "HHDFS76950200"

    api_url = "/uapi/overseas-price/v1/quotations/inquire-time-itemchartprice"

    params = {
        "AUTH": auth,
        "EXCD": excd,
        "SYMB": symb,
        "NMIN": nmin,
        "PINC": pinc,
        "NEXT": next,
        "NREC": nrec,
        "FILL": fill,
        "KEYB": keyb,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1.
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    current_data1 = pd.DataFrame([output_data])

                if dataframe1 is not None:
                    dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
                else:
                    dataframe1 = current_data1
            else:
                if dataframe1 is None:
                    dataframe1 = pd.DataFrame()
        else:
            if dataframe1 is None:
                dataframe1 = pd.DataFrame()

        # Process output2.
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    current_data2 = pd.DataFrame([output_data])

                if dataframe2 is not None:
                    dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
                else:
                    dataframe2 = current_data2
            else:
                if dataframe2 is None:
                    dataframe2 = pd.DataFrame()
        else:
            if dataframe2 is None:
                dataframe2 = pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_time_itemchartprice(
                auth,
                excd,
                symb,
                nmin,
                pinc,
                next,
                nrec,
                fill,
                keyb,
                "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > International news headlines [OverseasStock-053]
##############################################################################################

def news_title(
        info_gb: str = "",  # [Required] News category
        class_cd: str = "",  # [Required] News subcategory
        nation_cd: str = "",  # [Required] Country code (blank: all, CN: China, HK: Hong Kong, US: United States)
        exchange_cd: str = "",  # [Required] Exchange code
        symb: str = "",  # [Required] Stock symbol
        data_dt: str = "",  # [Required] Query date
        data_tm: str = "",  # [Required] Query time
        cts: str = "",  # [Required] Next-page key
        tr_cont: str = "",  # [Required] Pagination status flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Retrieve international news headlines.
    This API corresponds to the upper-right news list on screen [7702], International News, in Korea Investment Securities eFriend Plus HTS.

    Args:
        info_gb (str): [Required] News category
        class_cd (str): [Required] News subcategory
        nation_cd (str): [Required] Country code (blank: all, CN: China, HK: Hong Kong, US: United States)
        exchange_cd (str): [Required] Exchange code
        symb (str): [Required] Stock symbol
        data_dt (str): [Required] Query date
        data_tm (str): [Required] Query time
        cts (str): [Required] Next-page key
        tr_cont (str): [Required] Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: International news headlines

    Example:
        >>> df = news_title()
        >>> print(df)
    """

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "HHPSTH60100C1"  # Look up overseas news headlines.

    api_url = "/uapi/overseas-price/v1/quotations/news-title"

    params = {
        "INFO_GB": info_gb,  # News category
        "CLASS_CD": class_cd,  # News subcategory
        "NATION_CD": nation_cd,  # Country code
        "EXCHANGE_CD": exchange_cd,  # Exchange code
        "SYMB": symb,  # Stock symbol
        "DATA_DT": data_dt,  # Query date
        "DATA_TM": data_tm,  # Query time
        "CTS": cts  # Next-page key
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().outblock1)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return news_title(
                info_gb, class_cd, nation_cd, exchange_cd, symb, data_dt, data_tm, cts, "N", dataframe, depth + 1,
                max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock corporate actions for a period [OverseasStock-052]
##############################################################################################

def period_rights(
        rght_type_cd: str,  # Corporate action type code
        inqr_dvsn_cd: str,  # Query type code
        inqr_strt_dt: str,  # Query start date
        inqr_end_dt: str,  # Query end date
        pdno: str = "",  # Product number
        prdt_type_cd: str = "",  # Product type code
        NK50: str = "",  # Pagination key (NK50)
        FK50: str = "",  # Pagination search context (FK50)
        tr_cont: str = "",  # Pagination status flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Retrieve overseas stock corporate actions for the requested period.
    This API corresponds to screen [7520], Overseas Securities Corporate Actions by Period, in Korea Investment Securities eFriend Plus HTS.

    Corporate action details marked "Scheduled" may change and are for reference only.

    Args:
        rght_type_cd (str): [Required] Corporate action type (%%: all, 01: rights issue, 02: bonus issue, 03: dividend, 11: merger, 14: stock split, 15: reverse split, 17: capital reduction, 54: warrant exercise, 61: principal and interest repayment, 71: warrant expiry, 74: dividend option, 75: special dividend, 76: ISIN change, 77: subscription for forfeited shares)
        inqr_dvsn_cd (str): [Required] Query date category (02: local record date, 03: subscription start date, 04: subscription end date)
        inqr_strt_dt (str): [Required] Query start date (20250101)
        inqr_end_dt (str): [Required] Query end date (20250131)
        pdno (str): Product number
        prdt_type_cd (str): Product type code
        NK50 (str): Pagination key (NK50)
        FK50 (str): Pagination search context (FK50)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Overseas stock corporate actions for the requested period

    Example:
        >>> df = period_rights("%%", "02", "20240417", "20240417")
        >>> print(df)
    """

    # Validate required parameters.
    if rght_type_cd == "":
        raise ValueError(
            "rght_type_cd is required (e.g. '%%:전체, 01:유상, 02:무상, 03:배당, 11:합병,14:액면분할, 15:액면병합, 17:감자, 54:WR청구,61:원리금상환, 71:WR소멸, 74:배당옵션, 75:특별배당, 76:ISINCODE변경, 77:실권주청약')")

    if inqr_dvsn_cd == "":
        raise ValueError("inqr_dvsn_cd is required (e.g. '02:현지기준일, 03:청약시작일, 04:청약종료일')")

    if inqr_strt_dt == "":
        raise ValueError("inqr_strt_dt is required (e.g. '20250101')")

    if inqr_end_dt == "":
        raise ValueError("inqr_end_dt is required (e.g. '20250131')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "CTRGT011R"  # Look up overseas stock corporate actions by date range.

    api_url = "/uapi/overseas-price/v1/quotations/period-rights"

    params = {
        "RGHT_TYPE_CD": rght_type_cd,  # Corporate action type code
        "INQR_DVSN_CD": inqr_dvsn_cd,  # Query type code
        "INQR_STRT_DT": inqr_strt_dt,  # Query start date
        "INQR_END_DT": inqr_end_dt,  # Query end date
        "PDNO": pdno,  # Product number
        "PRDT_TYPE_CD": prdt_type_cd,  # Product type code
        "CTX_AREA_NK50": NK50,  # Pagination key (NK50)
        "CTX_AREA_FK50": FK50  # Pagination search context (FK50)
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont
        NK50 = res.getBody().ctx_area_nk50
        FK50 = res.getBody().ctx_area_fk50

        if tr_cont in ["M", "F"]:  # Another page is available.
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce load on the service.
            return period_rights(
                rght_type_cd, inqr_dvsn_cd, inqr_strt_dt, inqr_end_dt,
                pdno, prdt_type_cd, NK50, FK50, "N", dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Latest overseas stock execution prices [v1_OverseasStock-009]
##############################################################################################

def price(
        auth: str,  # User authorization information
        excd: str,  # Exchange code
        symb: str,  # Stock symbol
        env_dv: str = "real",  # Live or paper trading mode
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Latest overseas stock execution prices [v1_OverseasStock-009]
    Retrieve the latest execution prices for overseas stocks and return the response as a DataFrame.

    Args:
        auth (str): User authorization information
        excd (str): Exchange code (e.g. "NAS")
        symb (str): Stock symbol (e.g. "AAPL")
        env_dv (str): Trading environment (real: live, demo: paper)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Optional[pd.DataFrame]: Latest overseas stock execution prices

    Example:
        >>> df = price("", "NAS", "AAPL")
        >>> print(df)
    """
    # Configure logging.
    logger = logging.getLogger(__name__)

    # Validate required parameters.
    if not excd:
        logger.error("excd is required. (e.g. 'NAS')")
        raise ValueError("excd is required. (e.g. 'NAS')")

    if not symb:
        logger.error("symb is required. (e.g. 'AAPL')")
        raise ValueError("symb is required. (e.g. 'AAPL')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the transaction ID for live or paper trading.
    if env_dv == "real" or env_dv == "demo":
        tr_id = "HHDFS00000300"  # Transaction ID shared by live and paper trading
    else:
        logger.error("Invalid env_dv value: %s. Must be 'real' or 'demo'.", env_dv)
        raise ValueError("env_dv must be 'real' or 'demo'")

    api_url = "/uapi/overseas-price/v1/quotations/price"

    params = {
        "AUTH": auth,
        "EXCD": excd,
        "SYMB": symb,
    }

    # Call the API.
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return price(
                auth,
                excd,
                symb,
                env_dv,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Basic Quotes > Detailed overseas stock current quotes [v1_OverseasStock-029]
##############################################################################################

def price_detail(
        auth: str,  # User authorization information
        excd: str,  # Exchange name
        symb: str,  # Stock symbol
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Detailed overseas stock current quotes [v1_OverseasStock-029]
    Retrieve detailed current quotes for overseas stocks and return the response as a DataFrame.

    Args:
        auth (str): User authorization information
        excd (str): Exchange code (e.g. HKS, NYS, NAS, AMS, TSE, SHS, SZS, SHI, SZI, HSX, HNX, BAY, BAQ, BAA)
        symb (str): Stock symbol
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Optional[pd.DataFrame]: Detailed overseas stock current quotes

    Example:
        >>> df = price_detail(auth="your_auth_token", excd="NAS", symb="TSLA")
        >>> print(df)
    """
    # [Required parameter validation]
    if not excd:
        logger.error("excd is required. (e.g. 'NAS')")
        raise ValueError("excd is required. (e.g. 'NAS')")
    if not symb:
        logger.error("symb is required. (e.g. 'TSLA')")
        raise ValueError("symb is required. (e.g. 'TSLA')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHDFS76200200"

    api_url = "/uapi/overseas-price/v1/quotations/price-detail"

    params = {
        "AUTH": auth,
        "EXCD": excd,
        "SYMB": symb,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return price_detail(
                auth,
                excd,
                symb,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock corporate action details [OverseasStock-050]
##############################################################################################

def rights_by_ice(
        ncod: str,  # Country code (CN: China, HK: Hong Kong, US: United States, JP: Japan, VN: Vietnam)
        symb: str,  # Stock symbol
        st_ymd: str = "",  # Start date (defaults to three months ago)
        ed_ymd: str = ""  # End date (defaults to three months from now)
) -> pd.DataFrame:
    """
    Retrieve overseas stock corporate action details.
    This API corresponds to the "All" tab on screen [7833], Overseas Stock Corporate Actions (provided by ICE), in Korea Investment Securities eFriend Plus HTS.

    For the query period, use the redemption date for redemptions, early redemption date for early redemptions, effective date for ticker changes, and announcement date for other events.

    Args:
        ncod (str): [Required] Country code (CN: China, HK: Hong Kong, US: United States, JP: Japan, VN: Vietnam)
        symb (str): [Required] Stock symbol
        st_ymd (str): Start date (defaults to three months ago if omitted)
        ed_ymd (str): End date (defaults to three months from now if omitted)

    Returns:
        pd.DataFrame: Overseas stock corporate action details

    Raises:
        ValueError: A required parameter is missing

    Example:
        >>> df = rights_by_ice("US", "NVDL")
        >>> print(df)
    """

    # Validate required parameters.
    if ncod == "":
        raise ValueError("ncod is required (e.g. 'CN:중국,HK:홍콩,US:미국,JP:일본,VN:베트남')")

    if symb == "":
        raise ValueError("symb is required")

    tr_id = "HHDFS78330900"

    api_url = "/uapi/overseas-price/v1/quotations/rights-by-ice"

    params = {
        "NCOD": ncod,  # Country code
        "SYMB": symb,  # Stock symbol
        "ST_YMD": st_ymd,  # Start date
        "ED_YMD": ed_ymd  # End date
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output1)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Overseas Stocks] Market Analysis > Overseas stock product reference data [v1_OverseasStock-034]
##############################################################################################

def search_info(
        prdt_type_cd: str,  # Product type code
        pdno: str,  # Product number
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Overseas Stocks] Basic Quotes
    Overseas stock product reference data [v1_OverseasStock-034]
    Retrieve overseas stock product reference data and return the response as a DataFrame.

    Args:
        prdt_type_cd (str): 512: U.S. Nasdaq / 513: U.S. New York / 529: U.S. American Stock Exchange / 515: Japan / 501: Hong Kong / 543: Hong Kong CNY / 558: Hong Kong USD / 507: Hanoi, Vietnam / 508: Ho Chi Minh City, Vietnam / 551: Shanghai A, China / 552: Shenzhen A, China
        pdno (str): E.g. AAPL (Apple)
        tr_cont (str): Pagination status flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Optional[pd.DataFrame]: Overseas stock product reference data

    Example:
        >>> df = search_info(prdt_type_cd="512", pdno="AAPL")
        >>> print(df)
    """
    # [Required parameter validation]
    if not prdt_type_cd:
        logger.error("prdt_type_cd is required. (e.g. '512')")
        raise ValueError("prdt_type_cd is required. (e.g. '512')")
    if not pdno:
        logger.error("pdno is required. (e.g. 'AAPL')")
        raise ValueError("pdno is required. (e.g. 'AAPL')")

    # Check the recursion depth limit.
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "CTPF1702R"

    api_url = "/uapi/overseas-price/v1/quotations/search-info"

    params = {
        "PRDT_TYPE_CD": prdt_type_cd,
        "PDNO": pdno,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return search_info(
                prdt_type_cd,
                pdno,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()
