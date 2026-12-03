import logging
import time
import sys
from typing import Optional, Tuple

import pandas as pd

sys.path.extend(['..', '.'])
import kis_auth as ka

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


##############################################################################################
# [Domestic Stocks] Basic Quotes > Domestic stock after-hours order imbalance rankings[v1_domestic-stock-093]
##############################################################################################

def after_hour_balance(
        fid_input_price_1: str,  # Input price 1
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_div_cls_code: str,  # Classification code
        fid_input_iscd: str,  # Input stock code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_vol_cnt: str,  # Trading volume
        fid_input_price_2: str,  # Input price 2
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stock after-hours order imbalance rankings[v1_domestic-stock-093]
    Return domestic stock after-hours order imbalance rankings as a DataFrame.
    
    Args:
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_cond_mrkt_div_code (str): Market code (stock J)
        fid_cond_scr_div_code (str): Unique key( 20176 )
        fid_rank_sort_cls_code (str): 1 pre-market, 2 after-hours, 3 outstanding sell quantity, 4 outstanding buy quantity.
        fid_div_cls_code (str): 0 : all
        fid_input_iscd (str): 0000 for all securities, 0001 for KRX, 1001 for KOSDAQ, and 2001 for KOSPI 200
        fid_trgt_exls_cls_code (str): 0 : all
        fid_trgt_cls_code (str): 0 : all
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock after-hours order imbalance rankings data
        
    Example:
        >>> df = after_hour_balance(
        ...     fid_input_price_1="",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20176",
        ...     fid_rank_sort_cls_code="1",
        ...     fid_div_cls_code="0",
        ...     fid_input_iscd="0000",
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_trgt_cls_code="0",
        ...     fid_vol_cnt="",
        ...     fid_input_price_2=""
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/after-hour-balance"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20176')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20176')")

    if not fid_rank_sort_cls_code:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '1')")
        raise ValueError("fid_rank_sort_cls_code is required. (e.g. '1')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID

    tr_id = "FHPST01760000"

    # Set the request parameters
    params = {
        "fid_input_price_1": fid_input_price_1,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_vol_cnt": fid_vol_cnt,
        "fid_input_price_2": fid_input_price_2,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process data after a successful API call
    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge with the existing DataFrame
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        # Fetch the next page
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return after_hour_balance(
                fid_input_price_1,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_rank_sort_cls_code,
                fid_div_cls_code,
                fid_input_iscd,
                fid_trgt_exls_cls_code,
                fid_trgt_cls_code,
                fid_vol_cnt,
                fid_input_price_2,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Log any API call failure
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stocks ranked by number of block trades[domestic-stock-107]
##############################################################################################

def bulk_trans_num(
        fid_aply_rang_prc_2: str,  # Price range limit 2
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_div_cls_code: str,  # Classification code
        fid_input_price_1: str,  # Input price 1
        fid_aply_rang_prc_1: str,  # Price range limit 1
        fid_input_iscd_2: str,  # Input stock code 2
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_vol_cnt: str,  # Trading volume
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stocks ranked by number of block trades[domestic-stock-107]
    Return domestic stocks ranked by number of block trades as a DataFrame.
    
    Args:
        fid_aply_rang_prc_2 (str): maximum price
        fid_cond_mrkt_div_code (str): Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): Unique key(11909)
        fid_input_iscd (str): 0000: all, 0001: KRX, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX 100
        fid_rank_sort_cls_code (str): 0 highest buy count, 1 highest sell count.
        fid_div_cls_code (str): 0:all
        fid_input_price_1 (str): Minimum value per execution.
        fid_aply_rang_prc_1 (str): minimum price
        fid_input_iscd_2 (str): Leave blank for all stocks, or enter a stock code such as 000660.
        fid_trgt_exls_cls_code (str): 0:all
        fid_trgt_cls_code (str): 0:all
        fid_vol_cnt (str): minimum volume
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stocks ranked by number of block trades data
        
    Example:
        >>> df = bulk_trans_num(
                fid_aply_rang_prc_2="100000",
                fid_cond_mrkt_div_code="J",
                fid_cond_scr_div_code="11909",
                fid_input_iscd="0000",
                fid_rank_sort_cls_code="0",
                fid_div_cls_code="0",
                fid_input_price_1="50000",
                fid_aply_rang_prc_1="200000",
                fid_input_iscd_2="",
                fid_trgt_exls_cls_code="0",
                fid_trgt_cls_code="0",
                fid_vol_cnt="1000"
            )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/bulk-trans-num"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '11909')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '11909')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")

    if not fid_rank_sort_cls_code:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '0')")
        raise ValueError("fid_rank_sort_cls_code is required. (e.g. '0')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")

    if not fid_trgt_exls_cls_code:
        logger.error("fid_trgt_exls_cls_code is required. (e.g. '0')")
        raise ValueError("fid_trgt_exls_cls_code is required. (e.g. '0')")

    if not fid_trgt_cls_code:
        logger.error("fid_trgt_cls_code is required. (e.g. '0')")
        raise ValueError("fid_trgt_cls_code is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHKST190900C0"

    params = {
        "fid_aply_rang_prc_2": fid_aply_rang_prc_2,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_aply_rang_prc_1": fid_aply_rang_prc_1,
        "fid_input_iscd_2": fid_input_iscd_2,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_vol_cnt": fid_vol_cnt,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check whether another page is available
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return bulk_trans_num(
                fid_aply_rang_prc_2,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_rank_sort_cls_code,
                fid_div_cls_code,
                fid_input_price_1,
                fid_aply_rang_prc_1,
                fid_input_iscd_2,
                fid_trgt_exls_cls_code,
                fid_trgt_cls_code,
                fid_vol_cnt,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Log any API call failure
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Domestic stocks hitting their daily price limits [domestic-stock-190]
##############################################################################################

def capture_uplowprice(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:stock)
        fid_cond_scr_div_code: str,  # [Required] Screen filter code (e.g. 11300)
        fid_prc_cls_code: str,  # [Required] Price limit direction code (e.g. 0:upper price limit, 1:lower price limit)
        fid_div_cls_code: str,
        # [Required] Classification code (e.g. 0: at a daily price limit, 6: within 8% of a daily price limit, 5: within 10% of a daily price limit, 1: within 15% of a daily price limit, 2: within 20% of a daily price limit, 3: within 25% of a daily price limit)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 0000:all, 0001:KOSPI, 1001:KOSDAQ)
        fid_trgt_cls_code: str = "",  # Inclusion filter code
        fid_trgt_exls_cls_code: str = "",  # Exclusion filter code
        fid_input_price_1: str = "",  # Input price 1
        fid_input_price_2: str = "",  # Input price 2
        fid_vol_cnt: str = ""  # Trading volume
) -> pd.DataFrame:
    """
    Domestic stocks hitting their daily price limits API.
    This endpoint mirrors the live price-limit scanner on screen [0917] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:stock)
        fid_cond_scr_div_code (str): [Required] Screen filter code (e.g. 11300)
        fid_prc_cls_code (str): [Required] Price limit direction code (e.g. 0:upper price limit, 1:lower price limit)
        fid_div_cls_code (str): [Required] Filter code (0: at a price limit, 6: within 8%, 5: within 10%, 1: within 15%, 2: within 20%, 3: within 25%).
        fid_input_iscd (str): [Required] Input stock code (e.g. 0000:all, 0001:KOSPI, 1001:KOSDAQ)
        fid_trgt_cls_code (str): Inclusion filter code
        fid_trgt_exls_cls_code (str): Exclusion filter code
        fid_input_price_1 (str): Input price 1
        fid_input_price_2 (str): Input price 2
        fid_vol_cnt (str): Trading volume

    Returns:
        pd.DataFrame: Stocks at or near their daily price limits.
        
    Example:
        >>> df = capture_uplowprice("J", "11300", "0", "0", "0000")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/capture-uplowprice"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '11300')")

    if fid_prc_cls_code == "":
        raise ValueError("fid_prc_cls_code is required (e.g. '0', '1')")

    if fid_div_cls_code == "":
        raise ValueError("fid_div_cls_code is required (e.g. '0', '6', '5', '1', '2', '3')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '0000', '0001', '1001')")

    tr_id = "FHKST130000C0"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_PRC_CLS_CODE": fid_prc_cls_code,
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_TRGT_CLS_CODE": fid_trgt_cls_code,
        "FID_TRGT_EXLS_CLS_CODE": fid_trgt_exls_cls_code,
        "FID_INPUT_PRICE_1": fid_input_price_1,
        "FID_INPUT_PRICE_2": fid_input_price_2,
        "FID_VOL_CNT": fid_vol_cnt
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        return pd.DataFrame(res.getBody().output)
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Sectors and Other > Domestic market holidays[domestic-stock-040]
##############################################################################################

def chk_holiday(
        bass_dt: str,  # Reference date (YYYYMMDD)
        NK100: str = "",  # Pagination key
        FK100: str = "",  # Pagination search criteria
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Important: The domestic market holiday service (TCA0903R) uses the KIS ledger service. 
    Frequent calls can affect the service. Call it once a day when possible.

    Domestic market holidays API.
    Check whether the date is a business day, a trading day, a market-open day, or a settlement day.
    Use the market-open flag (opnd_yn) to check whether orders can be placed.
    
    Args:
        bass_dt (str): [Required] Reference date (e.g. YYYYMMDD)
        NK100 (str): Pagination key
        FK100 (str): Pagination search criteria
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Domestic market holidays data
        
    Example:
        >>> df = chk_holiday(bass_dt="20250630")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/chk-holiday"

    if bass_dt == "":
        raise ValueError("bass_dt is required (e.g. 'YYYYMMDD')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "CTCA0903R"  # Domestic market holidays

    params = {
        "BASS_DT": bass_dt,
        "CTX_AREA_FK": FK100,
        "CTX_AREA_NK": NK100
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
        FK100 = res.getBody().ctx_area_fk
        NK100 = res.getBody().ctx_area_nk

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return chk_holiday(
                bass_dt, NK100, FK100, "N", dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Sectors and Other > Interest-rate overview (domestic bond rates)[domestic-stock-155]
##############################################################################################

def comp_interest(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_div_cls_code: str,  # Classification code
        fid_div_cls_code1: str,  # Classification code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Interest-rate overview (domestic bond rates)[domestic-stock-155]
    Return interest-rate overview (domestic bond rates) as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code.
        fid_cond_scr_div_code (str): [Required] Screen filter code.
        fid_div_cls_code (str): [Required] Classification code.
        fid_div_cls_code1 (str): Classification code. A blank is allowed.
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Domestic bond rates
        
    Example:
        >>> df1, df2 = comp_interest('01', '20702', '1', '')
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/comp-interest"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. '01')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. '01')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20702')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20702')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '1')")
        raise ValueError("fid_div_cls_code is required. (e.g. '1')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHPST07020000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "FID_DIV_CLS_CODE1": fid_div_cls_code1,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                current_data1 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe1 = pd.concat([dataframe1, current_data1],
                                       ignore_index=True) if dataframe1 is not None else current_data1
            else:
                dataframe1 = dataframe1 if dataframe1 is not None else pd.DataFrame()

        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                current_data2 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe2 = pd.concat([dataframe2, current_data2],
                                       ignore_index=True) if dataframe2 is not None else current_data2
            else:
                dataframe2 = dataframe2 if dataframe2 is not None else pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return comp_interest(
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_div_cls_code,
                fid_div_cls_code1,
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
# [Domestic Stocks] Market Analysis > Program trading overview (daily)[domestic-stock-115]
##############################################################################################

def comp_program_trade_daily(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:stock,NX:NXT,UN:consolidated)
        fid_mrkt_cls_code: str,  # [Required] Market code (e.g. K:KOSPI,Q:KOSDAQ)
        fid_input_date_1: str = "",  # Search start date
        fid_input_date_2: str = ""  # Search end date
) -> pd.DataFrame:
    """
    Program trading overview (daily) API. 
    This endpoint mirrors the program trading summary on screen [0460] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:stock,NX:NXT,UN:consolidated)
        fid_mrkt_cls_code (str): [Required] Market code (e.g. K:KOSPI,Q:KOSDAQ)
        fid_input_date_1 (str): Search start date
        fid_input_date_2 (str): Search end date

    Returns:
        pd.DataFrame: Daily program trading overview
        
    Example:
        >>> df = comp_program_trade_daily("J", "K", "20250101", "20250617")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/comp-program-trade-daily"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:주식,NX:NXT,UN:통합')")

    if fid_mrkt_cls_code == "":
        raise ValueError("fid_mrkt_cls_code is required (e.g. 'K:코스피,Q:코스닥')")

    tr_id = "FHPPG04600001"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_MRKT_CLS_CODE": fid_mrkt_cls_code,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        return pd.DataFrame(res.getBody().output)
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Program trading overview (intraday) [domestic-stock-114]
##############################################################################################

def comp_program_trade_today(
        fid_cond_mrkt_div_code: str,  # [Required] Market code (J:KRX,NX:NXT,UN:consolidated)
        fid_mrkt_cls_code: str,  # [Required] Market code (K:KOSPI, Q:KOSDAQ)
        fid_sctn_cls_code: str = "",  # Interval code
        fid_input_iscd: str = "",  # Input stock code
        fid_cond_mrkt_div_code1: str = "",  # Market classification code
        fid_input_hour_1: str = ""  # Input time
) -> pd.DataFrame:
    """
    Program trading overview (intraday) API. 
    This endpoint mirrors the program trading summary on screen [0460] in KIS eFriend Plus.

    During market hours (09:00?15:30), the endpoint returns the most recent 30 minutes and has no pagination.
    After 15:30, bsop_hour can range from 153000 to 170000. Each timestamp shows the same closing data.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market code (e.g. J:KRX,NX:NXT,UN:consolidated)
        fid_mrkt_cls_code (str): [Required] Market code (e.g. K:KOSPI, Q:KOSDAQ)
        fid_sctn_cls_code (str): Interval code
        fid_input_iscd (str): Input stock code
        fid_cond_mrkt_div_code1 (str): Market classification code
        fid_input_hour_1 (str): Input time
        
    Returns:
        pd.DataFrame: Program trading summary.
        
    Example:
        >>> df = comp_program_trade_today("J", "K")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/comp-program-trade-today"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX,NX:NXT,UN:통합')")

    if fid_mrkt_cls_code == "":
        raise ValueError("fid_mrkt_cls_code is required (e.g. 'K:코스피, Q:코스닥')")

    tr_id = "FHPPG04600101"  # Program trading overview (intraday)

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,  # Market code
        "FID_MRKT_CLS_CODE": fid_mrkt_cls_code,  # Market code
        "FID_SCTN_CLS_CODE": fid_sctn_cls_code,  # Interval code
        "FID_INPUT_ISCD": fid_input_iscd,  # Input stock code
        "FID_COND_MRKT_DIV_CODE1": fid_cond_mrkt_div_code1,  # Market classification code
        "FID_INPUT_HOUR_1": fid_input_hour_1  # Input time
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # Convert the response array to a DataFrame
        current_data = pd.DataFrame(res.getBody().output)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stocks ranked by margin balance [domestic-stock-109]
##############################################################################################

def credit_balance(
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_option: str,  # Growth rate period
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_rank_sort_cls_code: str,  # Ranking sort code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stocks ranked by margin balance[domestic-stock-109]
    Return domestic stocks ranked by margin balance as a DataFrame.
    
    Args:
        fid_cond_scr_div_code (str): Unique key(11701)
        fid_input_iscd (str): 0000 for all securities, 0001 for KRX, 1001 for KOSDAQ, and 2001 for KOSPI 200,
        fid_option (str): 2~999
        fid_cond_mrkt_div_code (str): Market code (stock J)
        fid_rank_sort_cls_code (str): Margin loans: 0 highest balance ratio, 1 highest balance quantity, 2 highest balance amount, 3 largest increase in ratio, 4 largest decrease in ratio. Stock loans: 5?9, respectively.
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Domestic stocks ranked by margin balance data
        
    Example:
        >>> df1, df2 = credit_balance('11701', '0000', '2', 'J', '0')
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/credit-balance"
    # Validate required parameters
    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '11701')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '11701')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")

    if not fid_option:
        logger.error("fid_option is required. (e.g. '2')")
        raise ValueError("fid_option is required. (e.g. '2')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if fid_rank_sort_cls_code not in ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '0')")
        raise ValueError("fid_rank_sort_cls_code is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHKST17010000"

    params = {
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_OPTION": fid_option,
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 can be a single object and output2 an array
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating a DataFrame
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
        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 can be a single object and output2 an array
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating a DataFrame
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
            return credit_balance(
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_option,
                fid_cond_mrkt_div_code,
                fid_rank_sort_cls_code,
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
# [Domestic Stocks] Stock Information > Domestic stocks eligible for margin trading at KIS[domestic-stock-111]
##############################################################################################

def credit_by_company(
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_slct_yn: str,  # Selection flag
        fid_input_iscd: str,  # Input stock code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_cond_mrkt_div_code: str,  # Market filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Domestic stocks eligible for margin trading at KIS[domestic-stock-111]
    Return domestic stocks eligible for margin trading at KIS as a DataFrame.
    
    Args:
        fid_rank_sort_cls_code (str): 0 by code, 1 by name.
        fid_slct_yn (str): 0 margin orders allowed, 1 margin orders unavailable.
        fid_input_iscd (str): 0000: all, 0001: KRX, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX 100
        fid_cond_scr_div_code (str): Unique key(20477)
        fid_cond_mrkt_div_code (str): Market code (stock J)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stocks eligible for margin trading at KIS data
        
    Example:
        >>> df = credit_by_company(
        ...     fid_rank_sort_cls_code="1",
        ...     fid_slct_yn="0",
        ...     fid_input_iscd="0000",
        ...     fid_cond_scr_div_code="20477",
        ...     fid_cond_mrkt_div_code="J"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/credit-by-company"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_rank_sort_cls_code:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '1')")
        raise ValueError("fid_rank_sort_cls_code is required. (e.g. '1')")

    if not fid_slct_yn:
        logger.error("fid_slct_yn is required. (e.g. '0')")
        raise ValueError("fid_slct_yn is required. (e.g. '0')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20477')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20477')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID

    tr_id = "FHPST04770000"

    # Set the request parameters
    params = {
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_slct_yn": fid_slct_yn,
        "fid_input_iscd": fid_input_iscd,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process data after a successful API call
    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge with the existing DataFrame
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        # Fetch the next page
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return credit_by_company(
                fid_rank_sort_cls_code,
                fid_slct_yn,
                fid_input_iscd,
                fid_cond_scr_div_code,
                fid_cond_mrkt_div_code,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Log any API call failure
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Daily domestic stock margin balance trends[domestic-stock-110]
##############################################################################################

def daily_credit_balance(
        fid_cond_mrkt_div_code: str,  # [Required] Market classification code
        fid_cond_scr_div_code: str,  # [Required] Screen classification code
        fid_input_iscd: str,  # [Required] Stock symbol
        fid_input_date_1: str,  # [Required] Settlement date
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Daily domestic stock margin balance trends API.
    This endpoint mirrors the daily margin balance trend on screen [0476] in KIS eFriend Plus.
    Each call returns up to 30 records. Supply fid_input_date_1 to retrieve the next batch.
    
    Repayment quantity is the sum of repayments by sale and repayments in cash.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market classification code (e.g. J: stock)
        fid_cond_scr_div_code (str): [Required] Screen classification code (e.g. 20476)
        fid_input_iscd (str): [Required] Stock symbol (e.g. 005930)
        fid_input_date_1 (str): [Required] Settlement date (e.g. 20240313)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Daily domestic stock margin balance trends data
        
    Example:
        >>> df = daily_credit_balance("J", "20476", "005930", "20240313")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/daily-credit-balance"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '20476')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '005930')")

    if fid_input_date_1 == "":
        raise ValueError("fid_input_date_1 is required (e.g. '20240313')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "FHPST04760000"  # Daily domestic stock margin balance trends

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,  # Market classification code
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,  # Screen classification code
        "FID_INPUT_ISCD": fid_input_iscd,  # Stock code
        "FID_INPUT_DATE_1": fid_input_date_1  # Settlement date
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return daily_credit_balance(
                fid_cond_mrkt_div_code, fid_cond_scr_div_code, fid_input_iscd, fid_input_date_1, "N", dataframe,
                depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Daily stock lending trends by stock [domestic-stock-135]
##############################################################################################

def daily_loan_trans(
        mrkt_div_cls_code: str,  # [Required] Query type (1: KOSPI, 2: KOSDAQ, 3: individual stock).
        mksc_shrn_iscd: str,  # [Required] Stock symbol (e.g. 123456)
        start_date: str = "",  # Start date
        end_date: str = "",  # End date
        cts: str = ""  # Previous query key
) -> pd.DataFrame:
    """
    Daily stock lending trends by stock API.
    Each call returns up to 100 records. Change start_date and end_date to retrieve another batch.
    
    Args:
        mrkt_div_cls_code (str): [Required] Query type (1: KOSPI, 2: KOSDAQ, 3: individual stock).
        mksc_shrn_iscd (str): [Required] Stock symbol (e.g. 123456)
        start_date (str): Start date
        end_date (str): End date
        cts (str): Previous query key

    Returns:
        pd.DataFrame: Daily stock lending trends by stock data
        
    Example:
        >>> df = daily_loan_trans(mrkt_div_cls_code="1", mksc_shrn_iscd="005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/daily-loan-trans"

    # Validate required parameters
    if mrkt_div_cls_code == "":
        raise ValueError("mrkt_div_cls_code is required (e.g. '1', '2', '3')")

    if mksc_shrn_iscd == "":
        raise ValueError("mksc_shrn_iscd is required (e.g. '123456')")

    tr_id = "HHPST074500C0"

    params = {
        "MRKT_DIV_CLS_CODE": mrkt_div_cls_code,
        "MKSC_SHRN_ISCD": mksc_shrn_iscd,
        "START_DATE": start_date,
        "END_DATE": end_date,
        "CTS": cts
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        result_data = pd.DataFrame(res.getBody().output1)
        return result_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Daily domestic stock short-selling trends[domestic-stock-134]
##############################################################################################

def daily_short_sale(
        fid_cond_mrkt_div_code: str,  # [Required] Market classification code (e.g. J:stock)
        fid_input_iscd: str,  # [Required] Stock symbol (e.g. 123456)
        fid_input_date_1: str = "",  # Start date
        fid_input_date_2: str = ""  # End date
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve daily short-selling trends for domestic stocks.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market classification code (e.g. J:stock)
        fid_input_iscd (str): [Required] Stock symbol (e.g. 123456)
        fid_input_date_1 (str): Start date
        fid_input_date_2 (str): End date

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: DataFrames for output1 and output2.
        
    Example:
        >>> df1, df2 = daily_short_sale("J", "005930", "20240301", "20240328")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/daily-short-sale"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:주식')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    tr_id = "FHPST04830000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # Process output1 (convert the object to a DataFrame)
        output1_data = pd.DataFrame(res.getBody().output1, index=[0])

        # Process output2 (convert the array to a DataFrame)
        output2_data = pd.DataFrame(res.getBody().output2)

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stock moving-average deviation rankings [v1_domestic-stock-095]
##############################################################################################

def disparity(
        fid_input_price_2: str,  # Input price 2
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_div_cls_code: str,  # Classification code
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_hour_cls_code: str,  # Time period code
        fid_input_iscd: str,  # Input stock code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_input_price_1: str,  # Input price 1
        fid_vol_cnt: str,  # Trading volume
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stock moving-average deviation rankings[v1_domestic-stock-095]
    Return domestic stock moving-average deviation rankings as a DataFrame.
    
    Args:
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        fid_cond_mrkt_div_code (str): Market code (e.g. J:KRX, NX:NXT)
        fid_cond_scr_div_code (str): Unique key( 20178 )
        fid_div_cls_code (str): 0 all, 1 administrative issues, 2 investment caution, 3 investment warning, 4 preliminary investment risk, 5 investment risk, 6 common shares, 7 preferred shares.
        fid_rank_sort_cls_code (str): 0 highest price-to-moving-average ratios first, 1 lowest first.
        fid_hour_cls_code (str): Moving average period for the ratio (5, 10, 20, 60, or 120).
        fid_input_iscd (str): 0000 for all securities, 0001 for KRX, 1001 for KOSDAQ, and 2001 for KOSPI 200
        fid_trgt_cls_code (str): 0 : all
        fid_trgt_exls_cls_code (str): 0 : all
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock moving-average deviation rankings data
        
    Example:
        >>> df = disparity(
        ...     fid_input_price_2="",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20178",
        ...     fid_div_cls_code="0",
        ...     fid_rank_sort_cls_code="0",
        ...     fid_hour_cls_code="5",
        ...     fid_input_iscd="0000",
        ...     fid_trgt_cls_code="0",
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_vol_cnt=""
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/disparity"
    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20178')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20178')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")

    if not fid_rank_sort_cls_code:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '0')")
        raise ValueError("fid_rank_sort_cls_code is required. (e.g. '0')")

    if not fid_hour_cls_code:
        logger.error("fid_hour_cls_code is required. (e.g. '5')")
        raise ValueError("fid_hour_cls_code is required. (e.g. '5')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST01780000"

    params = {
        "fid_input_price_2": fid_input_price_2,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_hour_cls_code": fid_hour_cls_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_vol_cnt": fid_vol_cnt,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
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
            return disparity(
                fid_input_price_2,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_div_cls_code,
                fid_rank_sort_cls_code,
                fid_hour_cls_code,
                fid_input_iscd,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
                fid_input_price_1,
                fid_vol_cnt,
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
# [Domestic Stocks] Rankings > Domestic stocks ranked by dividend yield[domestic-stock-106]
##############################################################################################

def dividend_rate(
        cts_area: str,  # CTS_AREA
        gb1: str,  # KOSPI
        upjong: str,  # Sector category
        gb2: str,  # Stock selection
        gb3: str,  # Dividend type
        f_dt: str,  # Reference start date
        t_dt: str,  # Reference end date
        gb4: str,  # Final or interim dividend
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stocks ranked by dividend yield[domestic-stock-106]
    Return domestic stocks ranked by dividend yield as a DataFrame.
    
    Args:
        cts_area (str): blank
        gb1 (str): 0:all, 1:KOSPI,  2: KOSPI200, 3: KOSDAQ,
        upjong (str): KOSPI (0001 composite, 0002 large caps, ?, 0027 manufacturing), KOSDAQ (1001 composite, ?, 1041 IT components), KOSPI 200 (2001 KOSPI 200, 2007 KOSPI 100, 2008 KOSPI 50).
        gb2 (str): 0:all, 6:common stock, 7:preferred stock
        gb3 (str): 1 stock dividend, 2 cash dividend.
        f_dt (str): Start of the reference date range.
        t_dt (str): End of the reference date range.
        gb4 (str): 0 all, 1 year-end dividends, 2 interim dividends.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stocks ranked by dividend yield data
        
    Example:
        >>> df = dividend_rate(
        ...     cts_area=" ",
        ...     gb1="1",
        ...     upjong="0001",
        ...     gb2="0",
        ...     gb3="1",
        ...     f_dt="20230101",
        ...     t_dt="20231231",
        ...     gb4="0"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/dividend-rate"
    # Validate required parameters
    if not gb1:
        logger.error("gb1 is required. (e.g. '1')")
        raise ValueError("gb1 is required. (e.g. '1')")

    if not upjong:
        logger.error("upjong is required. (e.g. '0001')")
        raise ValueError("upjong is required. (e.g. '0001')")

    if not gb2:
        logger.error("gb2 is required. (e.g. '0')")
        raise ValueError("gb2 is required. (e.g. '0')")

    if not gb3:
        logger.error("gb3 is required. (e.g. '1')")
        raise ValueError("gb3 is required. (e.g. '1')")

    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    if not gb4:
        logger.error("gb4 is required. (e.g. '0')")
        raise ValueError("gb4 is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB13470100"

    params = {
        "CTS_AREA": cts_area,
        "GB1": gb1,
        "UPJONG": upjong,
        "GB2": gb2,
        "GB3": gb3,
        "F_DT": f_dt,
        "T_DT": t_dt,
        "GB4": gb4,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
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
            return dividend_rate(
                cts_area,
                gb1,
                upjong,
                gb2,
                gb3,
                f_dt,
                t_dt,
                gb4,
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
# [Domestic Stocks] Stock Information > Estimated earnings by domestic stock[domestic-stock-187]
##############################################################################################

def estimate_perform(
        sht_cd: str,  # Stock code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        dataframe3: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output3
        dataframe4: Optional[pd.DataFrame] = None,  # Accumulated DataFrame (output4)
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Estimated earnings by domestic stock[domestic-stock-187]
    Return estimated earnings by domestic stock as a DataFrame.
    
    Args:
        sht_cd (str): Stock code (e.g.: 265520)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        dataframe3 (Optional[pd.DataFrame]): Accumulated DataFrame for output3
        dataframe4 (Optional[pd.DataFrame]): Accumulated DataFrame (output4)
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]: Estimated earnings by domestic stock data
        
    Example:
        >>> df1, df2, df3, df4 = estimate_perform("265520")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/estimate-perform"
    # Validate required parameters
    if not sht_cd:
        logger.error("sht_cd is required. (e.g. '265520')")
        raise ValueError("sht_cd is required. (e.g. '265520')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return (
            dataframe1 if dataframe1 is not None else pd.DataFrame(),
            dataframe2 if dataframe2 is not None else pd.DataFrame(),
            dataframe3 if dataframe3 is not None else pd.DataFrame(),
            dataframe4 if dataframe4 is not None else pd.DataFrame()
        )

    tr_id = "HHKST668300C0"

    params = {
        "SHT_CD": sht_cd,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                current_data1 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe1 = pd.concat([dataframe1, current_data1],
                                       ignore_index=True) if dataframe1 is not None else current_data1
            else:
                dataframe1 = pd.DataFrame() if dataframe1 is None else dataframe1

        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                current_data2 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe2 = pd.concat([dataframe2, current_data2],
                                       ignore_index=True) if dataframe2 is not None else current_data2
            else:
                dataframe2 = pd.DataFrame() if dataframe2 is None else dataframe2

        # Process output3
        if hasattr(res.getBody(), 'output3'):
            output_data = res.getBody().output3
            if output_data:
                current_data3 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe3 = pd.concat([dataframe3, current_data3],
                                       ignore_index=True) if dataframe3 is not None else current_data3
            else:
                dataframe3 = pd.DataFrame() if dataframe3 is None else dataframe3

        # Process output4
        if hasattr(res.getBody(), 'output4'):
            output_data = res.getBody().output4
            if output_data:
                current_data4 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe4 = pd.concat([dataframe4, current_data4],
                                       ignore_index=True) if dataframe4 is not None else current_data4
            else:
                dataframe4 = pd.DataFrame() if dataframe4 is None else dataframe4

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return estimate_perform(
                sht_cd, dataframe1, dataframe2, dataframe3, dataframe4, "N", depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2, dataframe3, dataframe4
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Projected domestic stock closing prices[domestic-stock-120]
##############################################################################################

def exp_closing_price(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:stock)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 0000: all, 0001: exchange, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX100)
        fid_rank_sort_cls_code: str,  # [Required] Ranking sort code (e.g. 0:all, 1:Expected to close at the upper price limit, 2:Expected to close at the lower price limit, 3:Largest percentage gains from the previous price, 4:Largest percentage losses from the previous price)
        fid_cond_scr_div_code: str,  # [Required] Screen filter code (e.g. 11173)
        fid_blng_cls_code: str  # [Required] Affiliation code (e.g. 0:all, 1:Extended closing price range)
) -> pd.DataFrame:
    """
    Projected domestic stock closing prices API. 
    This endpoint mirrors the expected closing auction price on screen [0183] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:stock)
        fid_input_iscd (str): [Required] Input stock code (e.g. 0000: all, 0001: exchange, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX100)
        fid_rank_sort_cls_code (str): [Required] Sort code (0: all, 1: expected to close at the upper price limit, 2: expected to close at the lower limit, 3: highest percentage gain from previous value, 4: highest percentage loss).
        fid_cond_scr_div_code (str): [Required] Screen filter code (e.g. 11173)
        fid_blng_cls_code (str): [Required] Group code (0: all, 1: extended closing price range).

    Returns:
        pd.DataFrame: Projected domestic stock closing prices data
        
    Example:
        >>> df = exp_closing_price("J", "0001", "0", "11173", "0")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/exp-closing-price"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '0000', '0001', '1001', '2001', '4001')")

    if fid_rank_sort_cls_code == "":
        raise ValueError("fid_rank_sort_cls_code is required (e.g. '0', '1', '2', '3', '4')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '11173')")

    if fid_blng_cls_code == "":
        raise ValueError("fid_blng_cls_code is required (e.g. '0', '1')")

    tr_id = "FHKST117300C0"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_BLNG_CLS_CODE": fid_blng_cls_code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        return pd.DataFrame(res.getBody().output)
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Sectors and Other > Projected domestic stock index trends[domestic-stock-121]
##############################################################################################

def exp_index_trend(
        fid_mkop_cls_code: str,  # Trading session code
        fid_input_hour_1: str,  # Input time 1
        fid_input_iscd: str,  # Input stock code
        fid_cond_mrkt_div_code: str,  # Market filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Projected domestic stock index trends[domestic-stock-121]
    Return projected domestic stock index trends as a DataFrame.
    
    Args:
        fid_mkop_cls_code (str): 1 before market open, 2 at market close.
        fid_input_hour_1 (str): 10 (10 seconds), 30 (30 seconds), 60 (1 minute), 600 (10 minutes).
        fid_input_iscd (str): 0000:all, 0001:KOSPI, 1001:KOSDAQ, 2001:KOSPI200, 4001: KRX100
        fid_cond_mrkt_div_code (str): Market code (stock U)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Projected domestic stock index trends data
        
    Example:
        >>> df = exp_index_trend('1', '10', '0000', 'U')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/exp-index-trend"
    # Validate required parameters
    if not fid_mkop_cls_code:
        logger.error("fid_mkop_cls_code is required. (e.g. '1')")
        raise ValueError("fid_mkop_cls_code is required. (e.g. '1')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST01840000"

    params = {
        "FID_MKOP_CLS_CODE": fid_mkop_cls_code,
        "FID_INPUT_HOUR_1": fid_input_hour_1,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
    }

    # Call the API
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
            return exp_index_trend(
                fid_mkop_cls_code,
                fid_input_hour_1,
                fid_input_iscd,
                fid_cond_mrkt_div_code,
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
# [Domestic Stocks] Market Analysis > Projected domestic stock execution price trends[domestic-stock-118]
##############################################################################################

def exp_price_trend(
        fid_cond_mrkt_div_code: str,  # Market filter code (e.g. J)
        fid_input_iscd: str,  # Input stock code (e.g. 123456)
        fid_mkop_cls_code: str  # (e.g. 0:all, 4:Exclude zero execution volume)
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Projected domestic stock execution price trends API.
    This endpoint mirrors expected index trends on screen [0184] in KIS eFriend Plus.
    The response contains up to 30 records and has no pagination.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)
        fid_mkop_cls_code (str): [Required]  (e.g. 0:all, 4:Exclude zero execution volume)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2

    Example:
        >>> output1, output2 = exp_price_trend("J", "005930", "0")
        >>> print(output1)
        >>> print(output2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/exp-price-trend"

    if not fid_cond_mrkt_div_code:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if not fid_input_iscd:
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    if not fid_mkop_cls_code:
        raise ValueError("fid_mkop_cls_code is required (e.g. '0')")

    tr_id = "FHPST01810000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_MKOP_CLS_CODE": fid_mkop_cls_code,
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        output1_data = pd.DataFrame([res.getBody().output1])
        output2_data = pd.DataFrame(res.getBody().output2)

        logging.info("Data fetch complete.")
        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Sectors and Other > Projected domestic stock indices[domestic-stock-122]
##############################################################################################

def exp_total_index(
        fid_mrkt_cls_code: str,  # Market code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_mkop_cls_code: str,  # Trading session code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Projected domestic stock indices[domestic-stock-122]
    Return projected domestic stock indices as a DataFrame.
    
    Args:
        fid_mrkt_cls_code (str): 0:all K:exchange Q:KOSDAQ
        fid_cond_mrkt_div_code (str): Market code (sector U)
        fid_cond_scr_div_code (str): Unique key(11175)
        fid_input_iscd (str): 0000: all, 0001: KRX, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX 100
        fid_mkop_cls_code (str): 1 before market open, 2 at market close.
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Projected domestic stock indices data
        
    Example:
        >>> df1, df2 = exp_total_index(
        ...     fid_mrkt_cls_code="K",
        ...     fid_cond_mrkt_div_code="U",
        ...     fid_cond_scr_div_code="11175",
        ...     fid_input_iscd="1001",
        ...     fid_mkop_cls_code="1"
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/exp-total-index"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_mrkt_cls_code:
        logger.error("fid_mrkt_cls_code is required. (e.g. 'K')")
        raise ValueError("fid_mrkt_cls_code is required. (e.g. 'K')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '11175')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '11175')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '1001')")
        raise ValueError("fid_input_iscd is required. (e.g. '1001')")

    if not fid_mkop_cls_code:
        logger.error("fid_mkop_cls_code is required. (e.g. '1')")
        raise ValueError("fid_mkop_cls_code is required. (e.g. '1')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHKUP11750000"

    params = {
        "fid_mrkt_cls_code": fid_mrkt_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_mkop_cls_code": fid_mkop_cls_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                current_data1 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe1 = pd.concat([dataframe1, current_data1],
                                       ignore_index=True) if dataframe1 is not None else current_data1
            else:
                dataframe1 = pd.DataFrame() if dataframe1 is None else dataframe1
        else:
            dataframe1 = pd.DataFrame() if dataframe1 is None else dataframe1

        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                current_data2 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe2 = pd.concat([dataframe2, current_data2],
                                       ignore_index=True) if dataframe2 is not None else current_data2
            else:
                dataframe2 = pd.DataFrame() if dataframe2 is None else dataframe2
        else:
            dataframe2 = pd.DataFrame() if dataframe2 is None else dataframe2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return exp_total_index(
                fid_mrkt_cls_code,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_mkop_cls_code,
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
# [Domestic Stocks] Rankings > Projected domestic stock gainers and losers[v1_domestic-stock-103]
##############################################################################################

def exp_trans_updown(
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_aply_rang_prc_1: str,  # Price range limit 1
        fid_vol_cnt: str,  # Trading volume
        fid_pbmn: str,  # Trading value
        fid_blng_cls_code: str,  # Affiliation code
        fid_mkop_cls_code: str,  # Trading session code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Projected domestic stock gainers and losers[v1_domestic-stock-103]
    Return projected domestic stock gainers and losers as a DataFrame.
    
    Args:
        fid_rank_sort_cls_code (str): 0 percentage gain, 1 absolute gain, 2 unchanged, 3 percentage decline, 4 absolute decline, 5 executed volume, 6 traded value.
        fid_cond_mrkt_div_code (str): Market code (stock J)
        fid_cond_scr_div_code (str): Unique key(20182)
        fid_input_iscd (str): 0000: all, 0001: KRX, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX 100
        fid_div_cls_code (str): 0:all 1:common stock 2:preferred stock
        fid_aply_rang_prc_1 (str): Minimum price. Leave blank to include all prices.
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        fid_pbmn (str): Minimum traded value in thousands of won. Leave blank for all values.
        fid_blng_cls_code (str): 0: all
        fid_mkop_cls_code (str): 0 expected opening auction, 1 expected closing auction.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Projected domestic stock gainers and losers data
        
    Example:
        >>> df = exp_trans_updown(
        ...     fid_rank_sort_cls_code="0",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20182",
        ...     fid_input_iscd="0000",
        ...     fid_div_cls_code="0",
        ...     fid_aply_rang_prc_1="",
        ...     fid_vol_cnt="",
        ...     fid_pbmn="",
        ...     fid_blng_cls_code="0",
        ...     fid_mkop_cls_code="0"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/exp-trans-updown"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_rank_sort_cls_code:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '0')")
        raise ValueError("fid_rank_sort_cls_code is required. (e.g. '0')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20182')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20182')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")

    if not fid_blng_cls_code:
        logger.error("fid_blng_cls_code is required. (e.g. '0')")
        raise ValueError("fid_blng_cls_code is required. (e.g. '0')")

    if not fid_mkop_cls_code:
        logger.error("fid_mkop_cls_code is required. (e.g. '0')")
        raise ValueError("fid_mkop_cls_code is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST01820000"

    params = {
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_aply_rang_prc_1": fid_aply_rang_prc_1,
        "fid_vol_cnt": fid_vol_cnt,
        "fid_pbmn": fid_pbmn,
        "fid_blng_cls_code": fid_blng_cls_code,
        "fid_mkop_cls_code": fid_mkop_cls_code,
    }

    # Call the API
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
            return exp_trans_updown(
                fid_rank_sort_cls_code,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_div_cls_code,
                fid_aply_rang_prc_1,
                fid_vol_cnt,
                fid_pbmn,
                fid_blng_cls_code,
                fid_mkop_cls_code,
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
# [Domestic Stocks] Stock Information > Domestic stock balance sheet [v1_domestic-stock-078]
##############################################################################################

def finance_balance_sheet(
        fid_div_cls_code: str,  # Classification code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_input_iscd: str,  # Input stock code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Domestic stock balance sheet[v1_domestic-stock-078]
    Return domestic stock balance sheet as a DataFrame.
    
    Args:
        fid_div_cls_code (str): 0: yearly, 1: quarterly
        fid_cond_mrkt_div_code (str): J
        fid_input_iscd (str): 000660 : Stock code
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock balance sheet data
        
    Example:
        >>> df = finance_balance_sheet("0", "J", "000660")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/finance/balance-sheet"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '000660')")
        raise ValueError("fid_input_iscd is required. (e.g. '000660')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHKST66430100"

    params = {
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_input_iscd": fid_input_iscd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return finance_balance_sheet(
                fid_div_cls_code,
                fid_cond_mrkt_div_code,
                fid_input_iscd,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Handle API errors
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > Domestic stock financial ratios [v1_domestic-stock-080]
##############################################################################################

def finance_financial_ratio(
        fid_div_cls_code: str,  # Classification code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_input_iscd: str,  # Input stock code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Domestic stock financial ratios[v1_domestic-stock-080]
    Return domestic stock financial ratios as a DataFrame.
    
    Args:
        fid_div_cls_code (str): 0: yearly, 1: quarterly
        fid_cond_mrkt_div_code (str): J
        fid_input_iscd (str): 000660 : Stock code
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock financial ratios data
        
    Example:
        >>> df = finance_financial_ratio("0", "J", "000660")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/finance/financial-ratio"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '000660')")
        raise ValueError("fid_input_iscd is required. (e.g. '000660')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHKST66430300"

    params = {
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_input_iscd": fid_input_iscd,
    }

    # Call the API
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
            return finance_financial_ratio(
                fid_div_cls_code,
                fid_cond_mrkt_div_code,
                fid_input_iscd,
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
# [Domestic Stocks] Stock Information > Domestic stock growth ratios [v1_domestic-stock-085]
##############################################################################################

def finance_growth_ratio(
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_cond_mrkt_div_code: str,  # Market filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Domestic stock growth ratios[v1_domestic-stock-085]
    Return domestic stock growth ratios as a DataFrame.
    
    Args:
        fid_input_iscd (str): Input stock code (e.g.: '000660')
        fid_div_cls_code (str): Classification code (0: yearly, 1: quarterly)
        fid_cond_mrkt_div_code (str): Market filter code (e.g.: 'J')
        tr_cont (str): Pagination status flag (default: "")
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock growth ratios data
        
    Example:
        >>> df = finance_growth_ratio('005930', '1', 'J')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/finance/growth-ratio"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '000660')")
        raise ValueError("fid_input_iscd is required. (e.g. '000660')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0' or '1')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0' or '1')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID
    tr_id = "FHKST66430800"

    # Set the request parameters
    params = {
        "fid_input_iscd": fid_input_iscd,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process the API response
    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return finance_growth_ratio(
                fid_input_iscd,
                fid_div_cls_code,
                fid_cond_mrkt_div_code,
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
# [Domestic Stocks] Stock Information > Domestic stock income statement [v1_domestic-stock-079]
##############################################################################################

def finance_income_statement(
        fid_div_cls_code: str,  # Classification code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_input_iscd: str,  # Input stock code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    Return domestic stock income statement as a DataFrame.

    Args:
        fid_div_cls_code (str): Classification code (0: yearly, 1: quarterly)
        fid_cond_mrkt_div_code (str): Market filter code (e.g.: 'J')
        fid_input_iscd (str): Input stock code (e.g.: '000660')
        tr_cont (str): Pagination status flag (default: "")
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)

    Returns:
        Optional[pd.DataFrame]: Domestic stock income statement data

    Example:
        >>> df = finance_income_statement('1', 'J', '005930')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/finance/income-statement"
    # Validate required parameters
    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0' or '1')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0' or '1')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '000660')")
        raise ValueError("fid_input_iscd is required. (e.g. '000660')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHKST66430200"

    params = {
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_input_iscd": fid_input_iscd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return finance_income_statement(
                fid_div_cls_code,
                fid_cond_mrkt_div_code,
                fid_input_iscd,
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
# [Domestic Stocks] Stock Information > Other key domestic stock ratios[v1_domestic-stock-082]
##############################################################################################

def finance_other_major_ratios(
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_cond_mrkt_div_code: str,  # Market filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Other key domestic stock ratios[v1_domestic-stock-082]
    Return other key domestic stock ratios as a DataFrame.
    
    Args:
        fid_input_iscd (str): Stock code (e.g.: '000660')
        fid_div_cls_code (str): Classification code (e.g.: '0' - yearly, '1' - quarterly)
        fid_cond_mrkt_div_code (str): Market filter code (e.g.: 'J')
        tr_cont (str): Pagination flag (blank by default)
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame (default: None)
        depth (int): Current recursion depth (default: 0)
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Other key domestic stock ratios data
        
    Example:
        >>> df = finance_other_major_ratios('005930', '1', 'J')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/finance/other-major-ratios"
    # Validate required parameters
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '000660')")
        raise ValueError("fid_input_iscd is required. (e.g. '000660')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0' or '1')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0' or '1')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHKST66430500"

    params = {
        "fid_input_iscd": fid_input_iscd,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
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
            return finance_other_major_ratios(
                fid_input_iscd,
                fid_div_cls_code,
                fid_cond_mrkt_div_code,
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
# [Domestic Stocks] Stock Information > Domestic stock profitability ratios[v1_domestic-stock-081]
##############################################################################################

def finance_profit_ratio(
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_cond_mrkt_div_code: str,  # Market filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Domestic stock profitability ratios[v1_domestic-stock-081]
    Return domestic stock profitability ratios as a DataFrame.
    
    Args:
        fid_input_iscd (str): Input stock code (e.g.: '000660')
        fid_div_cls_code (str): Classification code (0: yearly, 1: quarterly)
        fid_cond_mrkt_div_code (str): Market filter code (e.g.: 'J')
        tr_cont (str): Pagination flag (blank by default)
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock profitability ratios data
        
    Example:
        >>> df = finance_profit_ratio('005930', '1', 'J')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/finance/profit-ratio"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '000660')")
        raise ValueError("fid_input_iscd is required. (e.g. '000660')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHKST66430400"

    params = {
        "fid_input_iscd": fid_input_iscd,
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return finance_profit_ratio(
                fid_input_iscd,
                fid_div_cls_code,
                fid_cond_mrkt_div_code,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Log any API call failure
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stock financial ratio rankings[v1_domestic-stock-092]
##############################################################################################

def finance_ratio(
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        fid_vol_cnt: str,  # Trading volume
        fid_input_option_1: str,  # Input option 1
        fid_input_option_2: str,  # Input option 2
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_blng_cls_code: str,  # Affiliation code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None  # Accumulated DataFrame
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stock financial ratio rankings[v1_domestic-stock-092]
    Return domestic stock financial ratio rankings as a DataFrame.
    
    Args:
        fid_trgt_cls_code (str): Inclusion filter code (0 : all)
        fid_cond_mrkt_div_code (str): Market filter code (J:KRX, NX:NXT)
        fid_cond_scr_div_code (str): Screen filter code (Unique key, 20175)
        fid_input_iscd (str): Input stock code (0000: all, 0001: exchange, 1001: KOSDAQ, 2001: KOSPI 200)
        fid_div_cls_code (str): Classification code (0 : all)
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        fid_vol_cnt (str): Minimum volume. Leave blank to include all volumes.
        fid_input_option_1 (str): Fiscal year, for example 2023.
        fid_input_option_2 (str): Reporting period (0: first quarter, 1: first half, 2: third quarter, 3: full year).
        fid_rank_sort_cls_code (str): Sort code (7: profitability, 11: financial stability, 15: growth, 20: operating activity).
        fid_blng_cls_code (str): Affiliation code (0)
        fid_trgt_exls_cls_code (str): Exclusion filter code (0 : all)
        tr_cont (str): Pagination flag (Blank for the first request, N for the next page)
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock financial ratio rankings data
        
    Example:
        >>> df = finance_ratio(
        ...     fid_trgt_cls_code="0",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20175",
        ...     fid_input_iscd="0000",
        ...     fid_div_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_input_price_2="",
        ...     fid_vol_cnt="",
        ...     fid_input_option_1="2023",
        ...     fid_input_option_2="3",
        ...     fid_rank_sort_cls_code="7",
        ...     fid_blng_cls_code="0",
        ...     fid_trgt_exls_cls_code="0"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/finance-ratio"
    # Validate required parameters
    if fid_trgt_cls_code == "":
        raise ValueError("대상 구분 코드 확인요망!!!")
    if fid_cond_mrkt_div_code != "J":
        raise ValueError("조건 시장 분류 코드 확인요망!!!")
    if fid_cond_scr_div_code != "20175":
        raise ValueError("조건 화면 분류 코드 확인요망!!!")
    if fid_input_iscd not in ["0000", "0001", "1001", "2001"]:
        raise ValueError("입력 종목코드 확인요망!!!")
    if fid_div_cls_code != "0":
        raise ValueError("분류 구분 코드 확인요망!!!")
    if fid_input_option_2 not in ["0", "1", "2", "3"]:
        raise ValueError("입력 옵션2 확인요망!!!")
    if fid_rank_sort_cls_code not in ["7", "11", "15", "20"]:
        raise ValueError("순위 정렬 구분 코드 확인요망!!!")
    if fid_blng_cls_code != "0":
        raise ValueError("소속 구분 코드 확인요망!!!")
    if fid_trgt_exls_cls_code != "0":
        raise ValueError("대상 제외 구분 코드 확인요망!!!")

    tr_id = "FHPST01750000"

    params = {
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_input_price_2": fid_input_price_2,
        "fid_vol_cnt": fid_vol_cnt,
        "fid_input_option_1": fid_input_option_1,
        "fid_input_option_2": fid_input_option_2,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_blng_cls_code": fid_blng_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            print("Call Next")
            ka.smart_sleep()
            return finance_ratio(
                fid_trgt_cls_code,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_div_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                fid_vol_cnt,
                fid_input_option_1,
                fid_input_option_2,
                fid_rank_sort_cls_code,
                fid_blng_cls_code,
                fid_trgt_exls_cls_code,
                "N", dataframe
            )
        else:
            print("The End")
            return dataframe
    else:
        # Handle errors
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > Domestic stock financial stability ratios[v1_domestic-stock-083]
##############################################################################################

def finance_stability_ratio(
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_cond_mrkt_div_code: str,  # Market filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Domestic stock financial stability ratios[v1_domestic-stock-083]
    Return domestic stock financial stability ratios as a DataFrame.
    
    Args:
        fid_input_iscd (str): Stock code (e.g.: '000660')
        fid_div_cls_code (str): Classification code (e.g.: '0' - yearly, '1' - quarterly)
        fid_cond_mrkt_div_code (str): Market filter code (e.g.: 'J')
        tr_cont (str): Pagination status flag (default: "")
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame (default: None)
        depth (int): Current recursion depth (default: 0)
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock financial stability ratios data
        
    Example:
        >>> df = finance_stability_ratio('005930', '1', 'J')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/finance/stability-ratio"
    # Validate required parameters
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '000660')")
        raise ValueError("fid_input_iscd is required. (e.g. '000660')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0' or '1')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0' or '1')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHKST66430600"

    params = {
        "fid_input_iscd": fid_input_iscd,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
    }

    # Call the API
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
            return finance_stability_ratio(
                fid_input_iscd,
                fid_div_cls_code,
                fid_cond_mrkt_div_code,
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
# [Domestic Stocks] Rankings > Percentage change rankings[v1_domestic-stock-088]
##############################################################################################

def fluctuation(
        fid_cond_mrkt_div_code: str,  # Required: Market filter code
        fid_cond_scr_div_code: str,  # Required: Screen filter code
        fid_input_iscd: str,  # Required: Input stock code
        fid_rank_sort_cls_code: str,  # Required: Ranking sort code
        fid_input_cnt_1: str,  # Required: Input count 1
        fid_prc_cls_code: str,  # Required: Price category code
        fid_input_price_1: str,  # Required: Input price 1
        fid_input_price_2: str,  # Required: Input price 2
        fid_vol_cnt: str,  # Required: Trading volume
        fid_trgt_cls_code: str,  # Required: Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Required: Exclusion filter code
        fid_div_cls_code: str,  # Required: Classification code
        fid_rsfl_rate1: str,  # Required: Percentage change 1
        fid_rsfl_rate2: str,  # Required: Percentage change 2
        tr_cont: str = "",  # Optional: Pagination flag
        dataframe: Optional[pd.DataFrame] = None  # Optional: Accumulated DataFrame
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings
    Percentage change rankings[v1_domestic-stock-088]
    Return domestic stock percentage change rankings as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): Market filter code (J:KRX, NX:NXT)
        fid_cond_scr_div_code (str): Screen filter code (20170: percentage price change).
        fid_input_iscd (str): Input stock code (0000: all)
        fid_rank_sort_cls_code (str): Sort code (0000: by percentage price change).
        fid_input_cnt_1 (str): Number of symbols to retrieve.
        fid_prc_cls_code (str): Price category code (0: all)
        fid_input_price_1 (str): Input price 1 (lower price limit)
        fid_input_price_2 (str): Input price 2 (upper price limit)
        fid_vol_cnt (str): Minimum trading volume.
        fid_trgt_cls_code (str): Nine-digit inclusion mask of "1" or "0". Deposit ratios: 30%, 40%, 50%, 60%, 100%. Margin guarantee ratios: 30%, 40%, 50%, 60%.
        fid_trgt_exls_cls_code (str): Ten-digit exclusion mask of "1" or "0". Categories include investment risk, warning or caution, administrative issues, liquidation trading, disclosure violations, preferred shares, suspended stocks, ETFs, ETNs, stocks ineligible for margin orders, and SPACs.
        fid_div_cls_code (str): Classification code (0: all)
        fid_rsfl_rate1 (str): Lower bound for percentage price declines.
        fid_rsfl_rate2 (str): Upper bound for percentage price gains.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        
    Returns:
        Optional[pd.DataFrame]: API response data
        
    Example:
        >>> df = fluctuation(fid_rsfl_rate2="10", fid_cond_mrkt_div_code="J", fid_cond_scr_div_code="20170", fid_input_iscd="0000", fid_rank_sort_cls_code="0000", fid_input_cnt_1="10", fid_prc_cls_code="0", fid_input_price_1="0", fid_input_price_2="1000000", fid_vol_cnt="100000", fid_trgt_cls_code="0", fid_trgt_exls_cls_code="0", fid_div_cls_code="0", fid_rsfl_rate1="0")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/fluctuation"
    if fid_cond_mrkt_div_code not in ["J", "W", "Q"]:
        raise ValueError("조건 시장 분류 코드 확인요망!!!")

    if fid_cond_scr_div_code != "20170":
        raise ValueError("조건 화면 분류 코드 확인요망!!!")

    tr_id = "FHPST01700000"  # Domestic stock percentage change rankings

    params = {
        "fid_rsfl_rate2": fid_rsfl_rate2,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_input_cnt_1": fid_input_cnt_1,
        "fid_prc_cls_code": fid_prc_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_input_price_2": fid_input_price_2,
        "fid_vol_cnt": fid_vol_cnt,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_rsfl_rate1": fid_rsfl_rate1
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":  # Another page is available
            print("Call Next")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return fluctuation(
                fid_rsfl_rate2, fid_cond_mrkt_div_code, fid_cond_scr_div_code,
                fid_input_iscd, fid_rank_sort_cls_code, fid_input_cnt_1,
                fid_prc_cls_code, fid_input_price_1, fid_input_price_2,
                fid_vol_cnt, fid_trgt_cls_code, fid_trgt_exls_cls_code,
                fid_div_cls_code, fid_rsfl_rate1, "N", dataframe
            )
        else:
            print("The End")
            return dataframe
    else:
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Preliminary trades by domestic institutions and foreign investors[domestic-stock-037]
##############################################################################################

def foreign_institution_total(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_etc_cls_code: str  # Other ranking category
) -> pd.DataFrame:
    """
    Retrieve preliminary stock trading totals for domestic institutions and foreign investors.

    This endpoint mirrors preliminary foreign and institutional stock trading totals on screen [0440] in eFriend Plus.

    These figures are cumulative totals of data entered by brokerage staff during the session. 
    Foreign investor entries are scheduled for 09:30, 11:20, 13:20, and 14:30. Institutional totals are scheduled for 10:00, 11:20, 13:20, and 14:30. 
    Actual entry times can differ by about 10 minutes and may change with market operations.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. V)
        fid_cond_scr_div_code (str): [Required] Screen filter code (e.g. 16449)
        fid_input_iscd (str): [Required] Instrument code (0000 all, 0001 KOSPI, 1001 KOSDAQ, ?). See the sector codes in the FAQ's domestic instrument downloads.
        fid_div_cls_code (str): [Required] Sort metric (0: quantity, 1: amount).
        fid_rank_sort_cls_code (str): [Required] Sort code (0: highest net buying, 1: highest net selling).
        fid_etc_cls_code (str): [Required] Investor category (0: all, 1: foreign investors, 2: institutions, 3: other).

    Returns:
        pd.DataFrame: Preliminary trades by domestic institutions and foreign investors data
        
    Example:
        >>> df = foreign_institution_total("V", "16449", "0000", "0", "0", "0")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/foreign-institution-total"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'V')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '16449')")

    if fid_input_iscd == "":
        raise ValueError(
            "fid_input_iscd is required (e.g. '0000:전체,0001:코스피,1001:코스닥,...,FAQ 종목정보 다운로드(국내) - 업종코드 참조 ')")

    if fid_div_cls_code == "":
        raise ValueError("fid_div_cls_code is required (e.g. '0:수량정열, 1:금액정열')")

    if fid_rank_sort_cls_code == "":
        raise ValueError("fid_rank_sort_cls_code is required (e.g. '0:순매수상위,1:순매도상위')")

    if fid_etc_cls_code == "":
        raise ValueError("fid_etc_cls_code is required (e.g. '0:전체,1:외국인,2:기관계,3:기타')")

    tr_id = "FHPTJ04400000"  # Preliminary trades by domestic institutions and foreign investors

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,  # Market filter code
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,  # Screen filter code
        "FID_INPUT_ISCD": fid_input_iscd,  # Input stock code
        "FID_DIV_CLS_CODE": fid_div_cls_code,  # Classification code
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,  # Ranking sort code
        "FID_ETC_CLS_CODE": fid_etc_cls_code  # Other ranking category
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)

        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Foreign broker net purchases by stock [domestic-stock-164]
##############################################################################################

def frgnmem_pchs_trend(
        fid_cond_mrkt_div_code: str,  # Market filter code (e.g. J)
        fid_input_iscd: str,  # Input stock code (e.g. 123456)
        fid_input_iscd_2: str  # Input stock code (e.g. 99999)
) -> pd.DataFrame:
    """
    Foreign broker net purchases by stock API.
    This endpoint mirrors net buying trends by foreign brokers on screen [0433] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)
        fid_input_iscd_2 (str): [Required] Input stock code (e.g. 99999)

    Returns:
        pd.DataFrame: Foreign broker net purchases by stock data

    Example:
        >>> df = frgnmem_pchs_trend("J", "005930", "99999")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/frgnmem-pchs-trend"

    if not fid_cond_mrkt_div_code:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if not fid_input_iscd:
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    if not fid_input_iscd_2:
        raise ValueError("fid_input_iscd_2 is required (e.g. '99999')")

    tr_id = "FHKST644400C0"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_ISCD_2": fid_input_iscd_2,
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        output_data = pd.DataFrame(res.getBody().output)

        logging.info("Data fetch complete.")
        return output_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Preliminary stock trades by foreign brokers [domestic-stock-161]
##############################################################################################

def frgnmem_trade_estimate(
        fid_cond_mrkt_div_code: str,
        fid_cond_scr_div_code: str,
        fid_input_iscd: str,
        fid_rank_sort_cls_code: str,
        fid_rank_sort_cls_code_2: str
) -> pd.DataFrame:
    """
    Preliminary stock trades by foreign brokers API.
    This endpoint mirrors preliminary stock trading totals by foreign brokers on screen [0430] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J)
        fid_cond_scr_div_code (str): [Required] Screen filter code (e.g. 16441)
        fid_input_iscd (str): [Required] Input stock code (e.g. 0000:all, 1001:KOSPI, 2001:KOSDAQ)
        fid_rank_sort_cls_code (str): [Required] Sort code (0: by amount, 1: by quantity).
        fid_rank_sort_cls_code_2 (str): [Required] Side sort code (0: by buys, 1: by sells).
        
    Returns:
        pd.DataFrame: Preliminary stock trades by foreign brokers data
        
    Example:
        >>> df = frgnmem_trade_estimate("J", "16441", "0000", "0", "0")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/frgnmem-trade-estimate"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '16441')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '0000')")

    if fid_rank_sort_cls_code == "":
        raise ValueError("fid_rank_sort_cls_code is required (e.g. '0')")

    if fid_rank_sort_cls_code_2 == "":
        raise ValueError("fid_rank_sort_cls_code_2 is required (e.g. '0')")

    tr_id = "FHKST644100C0"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,
        "FID_RANK_SORT_CLS_CODE_2": fid_rank_sort_cls_code_2
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Real-time brokerage trading activity (tick data)[domestic-stock-163]
##############################################################################################

def frgnmem_trade_trend(
        fid_cond_scr_div_code: str,  # Screen classification code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_input_iscd: str,  # Stock code
        fid_input_iscd_2: str,  # Brokerage code
        fid_mrkt_cls_code: str,  # Market code
        fid_vol_cnt: str,  # Trading volume
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Market Analysis 
    Real-time brokerage trading activity (tick data)[domestic-stock-163]
    Return real-time brokerage trading activity (tick data) as a DataFrame.
    
    Args:
        fid_cond_scr_div_code (str): 20432(primary key)
        fid_cond_mrkt_div_code (str): Set this to J.
        fid_input_iscd (str): Stock code such as 005930 (Samsung Electronics). Supply either FID_INPUT_ISCD or FID_MRKT_CLS_CODE.
        fid_input_iscd_2 (str): Member firm code, for example 99999 for all. See the domestic instrument downloads in the KIS Developers forum FAQ.
        fid_mrkt_cls_code (str): A all, K KOSPI, Q KOSDAQ, K2 KOSPI 200, W ELW. Supply either FID_MRKT_CLS_CODE or FID_INPUT_ISCD.
        fid_vol_cnt (str): minimum volume
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Real-time tick data for brokerage trading activity
        
    Example:
        >>> df1, df2 = frgnmem_trade_trend(
        ...     fid_cond_scr_div_code="20432",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_input_iscd="005930",
        ...     fid_input_iscd_2="99999",
        ...     fid_mrkt_cls_code="A",
        ...     fid_vol_cnt="1000"
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/frgnmem-trade-trend"
    # [Validate required parameters]
    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20432')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20432')")
    if not fid_cond_mrkt_div_code or fid_cond_mrkt_div_code != "J":
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '005930')")
        raise ValueError("fid_input_iscd is required. (e.g. '005930')")
    if not fid_input_iscd_2:
        logger.error("fid_input_iscd_2 is required. (e.g. '99999')")
        raise ValueError("fid_input_iscd_2 is required. (e.g. '99999')")
    if not fid_mrkt_cls_code:
        logger.error("fid_mrkt_cls_code is required. (e.g. 'A')")
        raise ValueError("fid_mrkt_cls_code is required. (e.g. 'A')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHPST04320000"

    params = {
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_ISCD_2": fid_input_iscd_2,
        "FID_MRKT_CLS_CODE": fid_mrkt_cls_code,
        "FID_VOL_CNT": fid_vol_cnt,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 can be a single object and output2 an array
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating a DataFrame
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
        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 can be a single object and output2 an array
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating a DataFrame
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
            return frgnmem_trade_trend(
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_input_iscd_2,
                fid_mrkt_cls_code,
                fid_vol_cnt,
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
# [Domestic Stocks] Rankings > Top 20 stocks viewed in HTS[domestic-stock-214]
##############################################################################################

def hts_top_view(
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Top 20 stocks viewed in HTS[domestic-stock-214]
    Return top 20 stocks viewed in HTS as a DataFrame.
    
    Args:
        tr_cont (str): Pagination flag (Blank for the first request, "N" for the next page)
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Top 20 stocks viewed in HTS data
        
    Example:
        >>> df = hts_top_view(tr_cont="", dataframe=None, depth=0, max_depth=10)
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/hts-top-view"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHMCM000100C0"

    # Use an empty dictionary because the request has no query parameters
    params = {}

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output1'):
            current_data = pd.DataFrame(res.getBody().output1)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Determine whether to fetch the next page
        tr_cont = res.getHeader().tr_cont
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return hts_top_view(
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Log any API call failure
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Investment account assets[v1_domestic-stock-048]
##############################################################################################

def inquire_account_balance(
        cano: str,  # [Required] Account number (e.g. 12345678)
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 19 or 21)
        inqr_dvsn_1: str = "",  # Query type 1
        bspr_bf_dt_aply_yn: str = ""  # Use the previous reference price date
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Investment account assets API.

    output1 mirrors the lower table of account asset allocation by settlement on screen [0891] in KIS eFriend Plus.
    
    Args:
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 19 or 21)
        inqr_dvsn_1 (str): Query type 1
        bspr_bf_dt_aply_yn (str): Whether to apply the previous reference price date.
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: DataFrames for output1 and output2
        
    Example:
        >>> df1, df2 = inquire_account_balance("12345678", "21")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-account-balance"

    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '19' or '21')")

    tr_id = "CTRP6548R"  # Investment account assets

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "INQR_DVSN_1": inqr_dvsn_1,  # Query type 1
        "BSPR_BF_DT_APLY_YN": bspr_bf_dt_aply_yn  # Use the previous reference price date
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 - array
        df1 = pd.DataFrame(res.getBody().output1)

        # output2 - object (convert the record to a DataFrame)
        df2 = pd.DataFrame([res.getBody().output2])

        logging.info("Data fetch complete.")
        return df1, df2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Stock quotes and projected executions[v1_domestic-stock-011]
##############################################################################################

def inquire_asking_price_exp_ccn(
        env_dv: str,  # Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # Market filter code (J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd: str  # Input stock code (123456)
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve bid and ask quotes and the expected execution price. Use the WebSocket API for real-time updates.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Quotes and projected executions
        
    Example:
        >>> result1, result2 = inquire_asking_price_exp_ccn(env_dv="real", fid_cond_mrkt_div_code="J", fid_input_iscd="005930")
        >>> print(result1)  # quote information
        >>> print(result2)  # Projected execution information
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-asking-price-exp-ccn"

    # Validate required parameters
    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX, NX:NXT, UN:통합')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHKST01010200"
    elif env_dv == "demo":
        tr_id = "FHKST01010200"
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,  # Market filter code
        "FID_INPUT_ISCD": fid_input_iscd  # Input stock code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 (object) -> quote information
        output1_data = pd.DataFrame([res.getBody().output1])

        # output2 (array) -> Projected execution information
        output2_data = pd.DataFrame([res.getBody().output2])

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Stock balances[v1_domestic-stock-006]
##############################################################################################

def inquire_balance(
        env_dv: str,  # Trading environment
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        afhr_flpr_yn: str,  # After-hours single-price session and exchange flag
        inqr_dvsn: str,  # Query type
        unpr_dvsn: str,  # Unit price type
        fund_sttl_icld_yn: str,  # Include fund settlements
        fncg_amt_auto_rdpt_yn: str,  # Repay loans automatically
        prcs_dvsn: str,  # Processing type
        FK100: str = "",  # Pagination search context (FK100)
        NK100: str = "",  # Pagination key (NK100)
        tr_cont: str = "",  # Pagination flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Stock balances API. 
    Live accounts return up to 50 records per call. Use pagination to retrieve additional records. 
    Paper accounts return up to 20 records per call. Use pagination to retrieve additional records. 

    * Positions sold in full today can appear with a zero balance. These zero-balance positions disappear after the final D-2 date.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        cano (str): [Required] Account number (e.g. First eight digits of the account number (8-2 format))
        acnt_prdt_cd (str): [Required] Account product code (the last two digits in the 8-2 account format)
        afhr_flpr_yn (str): [Required] After-hours session or exchange flag (N: default, Y: after-hours single-price session, X: NXT).
        inqr_dvsn (str): [Required] Query type (01: by loan date, 02: by symbol).
        unpr_dvsn (str): [Required] Unit price type (e.g. 01)
        fund_sttl_icld_yn (str): [Required] Include fund settlements (e.g. N, Y)
        fncg_amt_auto_rdpt_yn (str): [Required] Repay loans automatically (e.g. N)
        prcs_dvsn (str): [Required] Processing type (00: include previous-day trades, 01: exclude them).
        FK100 (str): Pagination search context (FK100)
        NK100 (str): Pagination key (NK100)
        tr_cont (str): Pagination flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Stock balances data (output1, output2)
        
    Example:
        >>> df1, df2 = inquire_balance(env_dv="real", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, afhr_flpr_yn="N", inqr_dvsn="01", unpr_dvsn="01", fund_sttl_icld_yn="N", fncg_amt_auto_rdpt_yn="N", prcs_dvsn="00")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-balance"

    # Validate required parameters
    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if cano == "":
        raise ValueError("cano is required (e.g. '계좌번호 체계(8-2)의 앞 8자리')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '계좌번호 체계(8-2)의 뒤 2자리')")

    if afhr_flpr_yn == "":
        raise ValueError("afhr_flpr_yn is required (e.g. 'N:기본값, Y:시간외단일가, X:NXT')")

    if inqr_dvsn == "":
        raise ValueError("inqr_dvsn is required (e.g. '01 – 대출일별 | 02 – 종목별')")

    if unpr_dvsn == "":
        raise ValueError("unpr_dvsn is required (e.g. '01')")

    if fund_sttl_icld_yn == "":
        raise ValueError("fund_sttl_icld_yn is required (e.g. 'N, Y')")

    if fncg_amt_auto_rdpt_yn == "":
        raise ValueError("fncg_amt_auto_rdpt_yn is required (e.g. 'N')")

    if prcs_dvsn == "":
        raise ValueError("prcs_dvsn is required (e.g. '00: 전일매매포함, 01:전일매매미포함')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "TTTC8434R"
    elif env_dv == "demo":
        tr_id = "VTTC8434R"
    else:
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "AFHR_FLPR_YN": afhr_flpr_yn,
        "OFL_YN": "",
        "INQR_DVSN": inqr_dvsn,
        "UNPR_DVSN": unpr_dvsn,
        "FUND_STTL_ICLD_YN": fund_sttl_icld_yn,
        "FNCG_AMT_AUTO_RDPT_YN": fncg_amt_auto_rdpt_yn,
        "PRCS_DVSN": prcs_dvsn,
        "CTX_AREA_FK100": FK100,
        "CTX_AREA_NK100": NK100
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        current_data1 = pd.DataFrame(res.getBody().output1)
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return inquire_balance(
                env_dv, cano, acnt_prdt_cd, afhr_flpr_yn, inqr_dvsn, unpr_dvsn,
                fund_sttl_icld_yn, fncg_amt_auto_rdpt_yn, prcs_dvsn, FK100, NK100,
                "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Stock balances and realized P&L[v1_domestic-stock-041]
##############################################################################################

def inquire_balance_rlz_pl(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        afhr_flpr_yn: str,  # After-hours single-price session flag
        inqr_dvsn: str,  # Query type
        unpr_dvsn: str,  # Unit price type
        fund_sttl_icld_yn: str,  # Include fund settlements
        fncg_amt_auto_rdpt_yn: str,  # Repay loans automatically
        prcs_dvsn: str,  # PRCS_DVSN
        ofl_yn: str = "",  # Offline flag
        cost_icld_yn: str = "",  # Include fees
        FK100: str = "",  # Pagination search context (FK100)
        NK100: str = "",  # Pagination key (NK100)
        tr_cont: str = "",  # Pagination flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Stock balances and realized P&L API.
    This endpoint mirrors domestic positions by execution on screen [0800] in KIS eFriend Plus.
    See Forum > Announcements > New API additions (stock balance with realized P&L and one other endpoint).
    
    Args:
        cano (str): [Required] First 8 digits of the 8-2 digit account number
        acnt_prdt_cd (str): [Required] Last 2 digits of the 8-2 digit account number
        afhr_flpr_yn (str): [Required] After-hours single-price session flag (N: default, Y: include that session).
        inqr_dvsn (str): [Required] Query type (00:all)
        unpr_dvsn (str): [Required] Unit price type (01: default).
        fund_sttl_icld_yn (str): [Required] Include fund settlements (N: exclude, Y: include).
        fncg_amt_auto_rdpt_yn (str): [Required] Automatic loan repayment flag (N: default).
        prcs_dvsn (str): [Required] Processing type (00: include previous-day trades, 01: exclude them).
        ofl_yn (str): Offline flag
        cost_icld_yn (str): Include fees
        FK100 (str): Pagination search context (FK100)
        NK100 (str): Pagination key (NK100)
        tr_cont (str): Pagination flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Stock balances and realized P&L data (output1, output2)
        
    Example:
        >>> df1, df2 = inquire_balance_rlz_pl(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, afhr_flpr_yn="N", inqr_dvsn="02", unpr_dvsn="01", fund_sttl_icld_yn="N", fncg_amt_auto_rdpt_yn="N", prcs_dvsn="01")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-balance-rlz-pl"

    # Validate required parameters
    if cano == "":
        raise ValueError("cano is required (e.g. '계좌번호 체계(8-2)의 앞 8자리')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '계좌번호 체계(8-2)의 뒤 2자리')")

    if afhr_flpr_yn == "":
        raise ValueError("afhr_flpr_yn is required (e.g. 'N:기본값, Y:시간외단일가')")

    if inqr_dvsn == "":
        raise ValueError("inqr_dvsn is required (e.g. '00:전체')")

    if unpr_dvsn == "":
        raise ValueError("unpr_dvsn is required (e.g. '01:기본값')")

    if fund_sttl_icld_yn == "":
        raise ValueError("fund_sttl_icld_yn is required (e.g. 'N:포함하지 않음, Y:포함')")

    if fncg_amt_auto_rdpt_yn == "":
        raise ValueError("fncg_amt_auto_rdpt_yn is required (e.g. 'N:기본값')")

    if prcs_dvsn == "":
        raise ValueError("prcs_dvsn is required (e.g. '00:전일매매포함, 01:전일매매미포함')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "TTTC8494R"  # Stock balances and realized P&L

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "AFHR_FLPR_YN": afhr_flpr_yn,
        "OFL_YN": ofl_yn,
        "INQR_DVSN": inqr_dvsn,
        "UNPR_DVSN": unpr_dvsn,
        "FUND_STTL_ICLD_YN": fund_sttl_icld_yn,
        "FNCG_AMT_AUTO_RDPT_YN": fncg_amt_auto_rdpt_yn,
        "PRCS_DVSN": prcs_dvsn,
        "COST_ICLD_YN": cost_icld_yn,
        "CTX_AREA_FK100": FK100,
        "CTX_AREA_NK100": NK100
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        current_data1 = pd.DataFrame(res.getBody().output1)
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2  
        current_data2 = pd.DataFrame(res.getBody().output2)
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return inquire_balance_rlz_pl(
                cano, acnt_prdt_cd, afhr_flpr_yn, inqr_dvsn, unpr_dvsn,
                fund_sttl_icld_yn, fncg_amt_auto_rdpt_yn, prcs_dvsn,
                ofl_yn, cost_icld_yn, FK100, NK100, "N",
                dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Stock executions[v1_domestic-stock-009]
##############################################################################################

def inquire_ccnl(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd: str  # [Required] Input stock code (e.g. 123456)
) -> pd.DataFrame:
    """
    Retrieve execution details for a domestic stock.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)

    Returns:
        pd.DataFrame: Stock executions data
        
    Example:
        >>> df = inquire_ccnl("real", "J", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-ccnl"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real:실전', 'demo:모의')")

    if fid_cond_mrkt_div_code == "" or fid_cond_mrkt_div_code is None:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX', 'NX:NXT', 'UN:통합')")

    if fid_input_iscd == "" or fid_input_iscd is None:
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHKST01010300"
    elif env_dv == "demo":
        tr_id = "FHKST01010300"
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Available margin purchase quantity and amount[v1_domestic-stock-042]
##############################################################################################

def inquire_credit_psamount(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        pdno: str,  # Stock code
        ord_dvsn: str,  # Order type
        crdt_type: str,  # Margin type
        cma_evlu_amt_icld_yn: str,  # Include the CMA valuation
        ovrs_icld_yn: str,  # Include overseas holdings
        ord_unpr: str = ""  # Order unit price
) -> pd.DataFrame:
    """
    Query purchasing power for margin orders.
    The response gives the available quantity and amount when buying on margin.
    
    Args:
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code
        pdno (str): [Required] Stock symbol
        ord_dvsn (str): [Required] Order type (00 limit, 01 market, 02 conditional limit, 03 best-price limit, 04 best-priority limit, 05 pre-market, 06 after-hours, 07 after-hours single-price auction, etc.).
        crdt_type (str): [Required] Credit type (21 new proprietary margin loan, 23 new distribution margin loan, 26 repay distribution stock loan, 28 repay proprietary stock loan, 25 repay proprietary margin loan, 27 repay distribution margin loan, 22 new distribution stock loan, 24 new proprietary stock loan).
        cma_evlu_amt_icld_yn (str): [Required] Include the CMA valuation
        ovrs_icld_yn (str): [Required] Include overseas holdings
        ord_unpr (str): Order price per share. KIS recommends "0" for pre-market, after-hours, and market orders.

    Returns:
        pd.DataFrame: Available margin purchase quantity and amount data
        
    Example:
        >>> df = inquire_credit_psamount(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, pdno="005930", ord_dvsn="00", crdt_type="21", cma_evlu_amt_icld_yn="N", ovrs_icld_yn="N")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-credit-psamount"

    # Validate required parameters
    if cano == "" or cano is None:
        raise ValueError("cano is required")

    if acnt_prdt_cd == "" or acnt_prdt_cd is None:
        raise ValueError("acnt_prdt_cd is required")

    if pdno == "" or pdno is None:
        raise ValueError("pdno is required")

    if ord_dvsn == "" or ord_dvsn is None:
        raise ValueError(
            "ord_dvsn is required (e.g. '00 : 지정가, 01 : 시장가, 02 : 조건부지정가, 03 : 최유리지정가, 04 : 최우선지정가, 05 : 장전 시간외, 06 : 장후 시간외, 07 : 시간외 단일가 등')")

    if crdt_type == "" or crdt_type is None:
        raise ValueError(
            "crdt_type is required (e.g. '21 : 자기융자신규, 23 : 유통융자신규, 26 : 유통대주상환, 28 : 자기대주상환, 25 : 자기융자상환, 27 : 유통융자상환, 22 : 유통대주신규, 24 : 자기대주신규')")

    if cma_evlu_amt_icld_yn == "" or cma_evlu_amt_icld_yn is None:
        raise ValueError("cma_evlu_amt_icld_yn is required")

    if ovrs_icld_yn == "" or ovrs_icld_yn is None:
        raise ValueError("ovrs_icld_yn is required")

    tr_id = "TTTC8909R"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "PDNO": pdno,
        "ORD_DVSN": ord_dvsn,
        "CRDT_TYPE": crdt_type,
        "CMA_EVLU_AMT_ICLD_YN": cma_evlu_amt_icld_yn,
        "OVRS_ICLD_YN": ovrs_icld_yn,
        "ORD_UNPR": ord_unpr
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output, index=[0])
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Daily stock orders and executions[v1_domestic-stock-005]
##############################################################################################

def inquire_daily_ccld(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        pd_dv: str,  # [Required] Whether the date is within the last three months (before:prior, inner:within)
        cano: str,  # [Required] Account number
        acnt_prdt_cd: str,  # [Required] Account product code
        inqr_strt_dt: str,  # [Required] Query start date
        inqr_end_dt: str,  # [Required] Query end date
        sll_buy_dvsn_cd: str,  # [Required] Buy/sell side code (00 : all / 01 : sell / 02 : buy)
        ccld_dvsn: str,  # [Required] Fill status (00 all / 01 filled / 02 unfilled)
        inqr_dvsn: str,  # [Required] Query type (00 descending order / 01 ascending order)
        inqr_dvsn_3: str,  # [Required] Query type 3 (00 all / 01 cash / 02 margin / 03 collateral / 04 stock borrowing / 05 stock lending / 06 New broker-funded margin loan or repayment / 07 New third-party margin loan or repayment)
        pdno: str = "",  # Product code
        ord_gno_brno: str = "",  # Order-issuing branch number
        odno: str = "",  # Order number assigned by KIS when the order was placed
        inqr_dvsn_1: str = "",  # Query type 1 (none: all / 1: ELW / 2: FreeBoard)
        FK100: str = "",  # Pagination search context (FK100) (Blank for the first request. Reuse the previous response value for subsequent requests.)
        NK100: str = "",  # Pagination key (NK100) (Blank for the first request. Reuse the previous response value for subsequent requests.)
        tr_cont: str = "",  # Pagination flag
        excg_id_dvsn_cd: Optional[str] = "KRX",  # Exchange ID code (KRX / NXT / SOR / ALL)
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Query daily stock orders and executions. 
    Live accounts return up to 100 records per call. Use pagination to retrieve additional records. 
    Paper accounts return up to 15 records per call. Use pagination to retrieve additional records. 

    * For executions older than three months (CTSC9115R), 
    heavy intraday trading can cause database backlogs and slow responses.
    1. When possible, query after the market closes at 15:30. 
    2. Use a shorter date range between INQR_STRT_DT and INQR_END_DT.
    KIS recommends these steps when querying older executions.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        pd_dv (str): [Required] Whether the date is within the last three months (e.g. before:prior, inner:within)
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code
        inqr_strt_dt (str): [Required] Query start date
        inqr_end_dt (str): [Required] Query end date
        sll_buy_dvsn_cd (str): [Required] Buy/sell side code (e.g. 00 : all / 01 : sell / 02 : buy)
        pdno (str): Product code
        ccld_dvsn (str): [Required] Fill status (e.g. 00 all / 01 filled / 02 unfilled)
        inqr_dvsn (str): [Required] Query type (e.g. 00 descending order / 01 ascending order)
        inqr_dvsn_3 (str): [Required] Query type 3 (00 all, 01 cash, 02 margin credit, 03 collateral, 04 stock borrowing, 05 lending, 06 new or repaid proprietary margin loans, 07 new or repaid distribution margin loans).
        ord_gno_brno (str): Order-issuing branch number
        odno (str): Order number assigned by KIS when the order was placed.
        inqr_dvsn_1 (str): Query type 1 (e.g. none: all / 1: ELW / 2: FreeBoard)
        FK100 (str): Pagination search context (FK100) (e.g. Blank for the first request. Reuse the previous response value for subsequent requests.)
        NK100 (str): Pagination key (NK100) (e.g. Blank for the first request. Reuse the previous response value for subsequent requests.)
        tr_cont (str): Pagination flag
        excg_id_dvsn_cd (Optional[str]): Exchange ID code (e.g. KRX / NXT / SOR / ALL)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: DataFrames for output1 and output2
        
    Example:
        >>> df1, df2 = inquire_daily_ccld(
        ...     env_dv="real", pd_dv="inner", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod,
        ...     inqr_strt_dt="20220810", inqr_end_dt="20220810", 
        ...     sll_buy_dvsn_cd="00", pdno="005930", ccld_dvsn="00", 
        ...     inqr_dvsn="00", inqr_dvsn_3="00"
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-daily-ccld"

    # Validate required parameters
    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real:실전', 'demo:모의')")

    if pd_dv == "":
        raise ValueError("pd_dv is required (e.g. 'before:이전', 'inner:이내')")

    if cano == "":
        raise ValueError("cano is required")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required")

    if inqr_strt_dt == "":
        raise ValueError("inqr_strt_dt is required")

    if inqr_end_dt == "":
        raise ValueError("inqr_end_dt is required")

    if sll_buy_dvsn_cd == "":
        raise ValueError("sll_buy_dvsn_cd is required (e.g. '00 : 전체 / 01 : 매도 / 02 : 매수')")

    if ccld_dvsn == "":
        raise ValueError("ccld_dvsn is required (e.g. '00 전체 / 01 체결 / 02 미체결')")

    if inqr_dvsn == "":
        raise ValueError("inqr_dvsn is required (e.g. '00 역순 / 01 정순')")

    if inqr_dvsn_3 == "":
        raise ValueError(
            "inqr_dvsn_3 is required (e.g. '00 전체 / 01 현금 / 02 신용 / 03 담보 / 04 대주 / 05 대여 / 06 자기융자신규/상환 / 07 유통융자신규/상환')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    # Set the transaction ID
    if env_dv == "real":
        if pd_dv == "before":
            tr_id = "CTSC9215R"
        elif pd_dv == "inner":
            tr_id = "TTTC0081R"
        else:
            raise ValueError("pd_dv can only be 'before' or 'inner'")
    elif env_dv == "demo":
        if pd_dv == "before":
            tr_id = "VTSC9215R"
        elif pd_dv == "inner":
            tr_id = "VTTC0081R"
        else:
            raise ValueError("pd_dv can only be 'before' or 'inner'")
    else:
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "INQR_STRT_DT": inqr_strt_dt,
        "INQR_END_DT": inqr_end_dt,
        "SLL_BUY_DVSN_CD": sll_buy_dvsn_cd,
        "PDNO": pdno,
        "CCLD_DVSN": ccld_dvsn,
        "INQR_DVSN": inqr_dvsn,
        "INQR_DVSN_3": inqr_dvsn_3,
        "ORD_GNO_BRNO": ord_gno_brno,
        "ODNO": odno,
        "INQR_DVSN_1": inqr_dvsn_1,
        "CTX_AREA_FK100": FK100,
        "CTX_AREA_NK100": NK100
    }

    if excg_id_dvsn_cd is not None:
        params["EXCG_ID_DVSN_CD"] = excg_id_dvsn_cd

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 as an array
        current_data1 = pd.DataFrame(res.getBody().output1)
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 as an object
        current_data2 = pd.DataFrame([res.getBody().output2])
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return inquire_daily_ccld(
                env_dv, pd_dv, cano, acnt_prdt_cd, inqr_strt_dt, inqr_end_dt,
                sll_buy_dvsn_cd, pdno, ccld_dvsn, inqr_dvsn, inqr_dvsn_3,
                ord_gno_brno, odno, inqr_dvsn_1, FK100, NK100, "N",
                excg_id_dvsn_cd, dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Domestic sector prices (daily, weekly, monthly, yearly)[v1_domestic-stock-021]
##############################################################################################

def inquire_daily_indexchartprice(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_input_iscd: str,  # Detailed sector code
        fid_input_date_1: str,  # Query start date
        fid_input_date_2: str,  # Query end date
        fid_period_div_code: str,  # Period code
        env_dv: str = "real",  # [Additional] Trading environment (real: live, demo: paper)
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Domestic sector prices (daily, weekly, monthly, yearly)[v1_domestic-stock-021]
    Return domestic sector prices (daily, weekly, monthly, yearly) as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): sector : U
        fid_input_iscd (str): 0001 composite, 0002 large caps, etc. See sector codes in the portal FAQ's domestic instrument downloads.
        fid_input_date_1 (str): Query start date (e.g. 20220501)
        fid_input_date_2 (str): Query end date (e.g. 20220530)
        fid_period_div_code (str): D daily, W weekly, M monthly, Y yearly.
        env_dv (str): [Additional] Trading environment (real:live, demo:paper, default: 'real')
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Domestic sector prices (daily, weekly, monthly, yearly) data
        
    Example:
        >>> df1, df2 = inquire_daily_indexchartprice(
        ...     fid_cond_mrkt_div_code="U",
        ...     fid_input_iscd="0001",
        ...     fid_input_date_1="20220501",
        ...     fid_input_date_2="20220530",
        ...     fid_period_div_code="D",
        ...     env_dv="real"  # live trading
        ... )
        >>> df1, df2 = inquire_daily_indexchartprice(
        ...     fid_cond_mrkt_div_code="U",
        ...     fid_input_iscd="0001",
        ...     fid_input_date_1="20220501",
        ...     fid_input_date_2="20220530",
        ...     fid_period_div_code="D",
        ...     env_dv="demo"  # paper trading
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice"
    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0001')")
        raise ValueError("fid_input_iscd is required. (e.g. '0001')")

    if not fid_input_date_1:
        logger.error("fid_input_date_1 is required. (e.g. '20220501')")
        raise ValueError("fid_input_date_1 is required. (e.g. '20220501')")

    if not fid_input_date_2:
        logger.error("fid_input_date_2 is required. (e.g. '20220530')")
        raise ValueError("fid_input_date_2 is required. (e.g. '20220530')")

    if not fid_period_div_code:
        logger.error("fid_period_div_code is required. (e.g. 'D')")
        raise ValueError("fid_period_div_code is required. (e.g. 'D')")

    # Validate env_dv for paper trading support
    if env_dv not in ["real", "demo"]:
        logger.error("env_dv must be 'real' or 'demo'")
        raise ValueError("env_dv must be 'real' or 'demo'")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    # Set the API URL

    # Select the transaction ID for the trading environment
    if env_dv == "real" or env_dv == "demo":
        tr_id = "FHKUP03500100"  # Transaction ID for live trading
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2,
        "FID_PERIOD_DIV_CODE": fid_period_div_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                current_data1 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe1 = pd.concat([dataframe1, current_data1],
                                       ignore_index=True) if dataframe1 is not None else current_data1
            else:
                dataframe1 = dataframe1 if dataframe1 is not None else pd.DataFrame()
        else:
            dataframe1 = dataframe1 if dataframe1 is not None else pd.DataFrame()

        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                current_data2 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe2 = pd.concat([dataframe2, current_data2],
                                       ignore_index=True) if dataframe2 is not None else current_data2
            else:
                dataframe2 = dataframe2 if dataframe2 is not None else pd.DataFrame()
        else:
            dataframe2 = dataframe2 if dataframe2 is not None else pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_daily_indexchartprice(
                fid_cond_mrkt_div_code,
                fid_input_iscd,
                fid_input_date_1,
                fid_input_date_2,
                fid_period_div_code,
                env_dv,  # Add the env_dv parameter
                dataframe1,
                dataframe2,
                "N", depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Domestic stock prices (daily, weekly, monthly, yearly)[v1_domestic-stock-016]
##############################################################################################

def inquire_daily_itemchartprice(
        env_dv: str,  # Trading environment
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_input_iscd: str,  # Input stock code
        fid_input_date_1: str,  # Input date 1
        fid_input_date_2: str,  # Input date 2
        fid_period_div_code: str,  # Period code
        fid_org_adj_prc: str  # Use adjusted or unadjusted prices
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Domestic stock prices (daily, weekly, monthly, yearly) API.
    Live and paper accounts return up to 100 records per call.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Input stock code (e.g. Stock code (ex 005930 Samsung Electronics))
        fid_input_date_1 (str): [Required] Input date 1 (e.g. Query start date)
        fid_input_date_2 (str): [Required] Query end date. Requests return up to 100 entries.
        fid_period_div_code (str): [Required] Bar period (D: daily, W: weekly, M: monthly, Y: yearly).
        fid_org_adj_prc (str): [Required] Price adjustment (0: adjusted, 1: unadjusted).

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> df1, df2 = inquire_daily_itemchartprice("real", "J", "005930", "20220101", "20220809", "D", "1")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"

    # Validate required parameters
    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX, NX:NXT, UN:통합')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '종목코드 (ex 005930 삼성전자)')")

    if fid_input_date_1 == "":
        raise ValueError("fid_input_date_1 is required (e.g. '조회 시작일자')")

    if fid_input_date_2 == "":
        raise ValueError("fid_input_date_2 is required (e.g. '조회 종료일자 (최대 100개)')")

    if fid_period_div_code == "":
        raise ValueError("fid_period_div_code is required (e.g. 'D:일봉 W:주봉, M:월봉, Y:년봉')")

    if fid_org_adj_prc == "":
        raise ValueError("fid_org_adj_prc is required (e.g. '0:수정주가 1:원주가')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHKST03010100"
    elif env_dv == "demo":
        tr_id = "FHKST03010100"
    else:
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2,
        "FID_PERIOD_DIV_CODE": fid_period_div_code,
        "FID_ORG_ADJ_PRC": fid_org_adj_prc
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # Process output1 (convert the object to a DataFrame)
        output1_data = pd.DataFrame([res.getBody().output1])

        # Process output2 (convert the array to a DataFrame)
        output2_data = pd.DataFrame(res.getBody().output2)

        return (output1_data, output2_data)
    else:
        res.printError(url=api_url)
        return (pd.DataFrame(), pd.DataFrame())


##############################################################################################
# [Domestic Stocks] Basic Quotes > Daily after-hours stock prices[v1_domestic-stock-026]
##############################################################################################

def inquire_daily_overtimeprice(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J)
        fid_input_iscd: str  # [Required] Input stock code
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve daily after-hours stock prices for the most recent 30 days.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J)
        fid_input_iscd (str): [Required] Input stock code

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Tuple of DataFrames (output1, output2)
        
    Example:
        >>> result1, result2 = inquire_daily_overtimeprice("real", "J", "005930")
        >>> print(result1)
        >>> print(result2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-daily-overtimeprice"

    # Validate required parameters
    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHPST02320000"
    elif env_dv == "demo":
        tr_id = "FHPST02320000"
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 (object) -> DataFrame
        output1_data = pd.DataFrame(res.getBody().output1, index=[0])

        # output2 (array) -> DataFrame  
        output2_data = pd.DataFrame(res.getBody().output2)

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Historical stock prices[v1_domestic-stock-010]
##############################################################################################

def inquire_daily_price(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. Stock code (ex 005930 Samsung Electronics))
        fid_period_div_code: str,  # [Required] Period code (D: last 30 trading days, W: last 30 weeks, M: last 30 months).
        fid_org_adj_prc: str
        # [Required] Adjusted or unadjusted prices (e.g. 0:unadjusted prices, 1:adjusted prices, *Adjusted prices align historical quotes with current prices after corporate actions such as splits and reverse splits)
) -> pd.DataFrame:
    """
    Retrieve daily, weekly, or monthly stock prices for the latest 30 periods.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)  
        fid_input_iscd (str): [Required] Input stock code (e.g. Stock code (ex 005930 Samsung Electronics))
        fid_period_div_code (str): [Required] Period code (D: last 30 trading days, W: last 30 weeks, M: last 30 months).
        fid_org_adj_prc (str): [Required] Price adjustment (0: unadjusted, 1: adjusted). Adjusted prices scale historical prices to account for corporate actions such as splits and reverse splits.

    Returns:
        pd.DataFrame: Historical stock prices data
        
    Raises:
        ValueError: A required parameter is missing.
        
    Example:
        >>> df = inquire_daily_price("real", "J", "005930", "D", "1")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-daily-price"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "" or fid_cond_mrkt_div_code is None:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX, NX:NXT, UN:통합')")

    if fid_input_iscd == "" or fid_input_iscd is None:
        raise ValueError("fid_input_iscd is required (e.g. '종목코드 (ex 005930 삼성전자)')")

    if fid_period_div_code == "" or fid_period_div_code is None:
        raise ValueError("fid_period_div_code is required (e.g. 'D:(일)최근 30거래일, W:(주)최근 30주, M:(월)최근 30개월')")

    if fid_org_adj_prc == "" or fid_org_adj_prc is None:
        raise ValueError(
            "fid_org_adj_prc is required (e.g. '0:수정주가미반영, 1:수정주가반영, *수정주가는 액면분할/액면병합 등 권리 발생 시 과거 시세를 현재 주가에 맞게 보정한 가격')")

    # Set the transaction ID (Live/paper trading same for both)
    if env_dv == "real":
        tr_id = "FHKST01010400"
    elif env_dv == "demo":
        tr_id = "FHKST01010400"
    else:
        raise ValueError("env_dv can only be real or demo")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_PERIOD_DIV_CODE": fid_period_div_code,
        "FID_ORG_ADJ_PRC": fid_org_adj_prc
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # Convert the response array to a DataFrame
        current_data = pd.DataFrame(res.getBody().output)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Daily buy and sell executions by stock [v1_domestic-stock-056]
##############################################################################################

def inquire_daily_trade_volume(
        fid_cond_mrkt_div_code: str,  # FID Market filter code
        fid_input_iscd: str,  # FID Input stock code
        fid_period_div_code: str,  # FID Period code
        fid_input_date_1: str = "",  # FID Input date 1
        fid_input_date_2: str = ""  # FID Input date 2
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve daily buy and sell execution volumes by stock. Live accounts return up to 100 records per call.
    The response includes the domestic stock's daily executed buy and sell volumes.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] FID Market filter code (J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] FID Input stock code (e.g. 123456)
        fid_period_div_code (str): [Required] FID Period code (e.g. D)
        fid_input_date_1 (str): FID Input date 1
        fid_input_date_2 (str): FID Input date 2

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: DataFrames for output1 and output2
        
    Example:
        >>> df1, df2 = inquire_daily_trade_volume("J", "005930", "D")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-daily-trade-volume"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '005930')")

    if fid_period_div_code == "":
        raise ValueError("fid_period_div_code is required (e.g. 'D')")

    tr_id = "FHKST03010800"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_PERIOD_DIV_CODE": fid_period_div_code,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 (object) - single record
        output1_data = pd.DataFrame([res.getBody().output1])

        # output2 (array) - array data
        output2_data = pd.DataFrame(res.getBody().output2)

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] ELW Quotes > Current ELW quotes [v1_domestic-stock-014]
##############################################################################################

def inquire_elw_price(
        fid_cond_mrkt_div_code: str,  # FID Market filter code
        fid_input_iscd: str,  # FID Input stock code
        env_dv: str = "real",  # Trading environment (real: live, demo: paper)
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] ELW Quotes 
    Current ELW quotes[v1_domestic-stock-014]
    Return current ELW quotes as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): FID Market filter code (e.g.: 'W')
        fid_input_iscd (str): FID Input stock code (e.g.: '000660')
        env_dv (str): [Additional] Trading environment (real:live, demo:paper, default: 'real')
        tr_cont (str): Pagination flag (default: '')
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame (default: None)
        depth (int): Current recursion depth (default: 0)
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Current ELW quotes data
        
    Example:
        >>> df = inquire_elw_price('W', '000660', env_dv='real')  # live trading
        >>> df = inquire_elw_price('W', '000660', env_dv='demo')  # paper trading
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-elw-price"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'W')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'W')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '000660')")
        raise ValueError("fid_input_iscd is required. (e.g. '000660')")

    # Validate env_dv for paper trading support
    if env_dv not in ["real", "demo"]:
        logger.error("env_dv must be 'real' or 'demo'")
        raise ValueError("env_dv must be 'real' or 'demo'")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL

    # Select the transaction ID for the trading environment
    if env_dv == "real" or env_dv == "demo":
        tr_id = "FHKEW15010000"  # Transaction ID for live trading

    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    # Set the request parameters
    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process the API response
    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_elw_price(
                fid_cond_mrkt_div_code,
                fid_input_iscd,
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
# [Domestic Stocks] Sectors and Other > Domestic sector prices by category[v1_domestic-stock-066]
##############################################################################################

def inquire_index_category_price(
        fid_cond_mrkt_div_code: str,  # FID Market filter code
        fid_input_iscd: str,  # FID Input stock code
        fid_cond_scr_div_code: str,  # FID Screen filter code
        fid_mrkt_cls_code: str,  # FID Market code
        fid_blng_cls_code: str,  # FID Affiliation code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Domestic sector prices by category[v1_domestic-stock-066]
    Return domestic sector prices by category as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): Market code (sector U)
        fid_input_iscd (str): KOSPI (0001), KOSDAQ (1001), KOSPI 200 (2001), etc. See sector codes in the portal FAQ's domestic instrument downloads.
        fid_cond_scr_div_code (str): Unique key( 20214 )
        fid_mrkt_cls_code (str): Market code(K:exchange, Q:KOSDAQ, K2:KOSPI200)
        fid_blng_cls_code (str): Classification by market code. K (exchange): 0 all industries, 1 other, 2 capital category, 3 business category. Q (KOSDAQ): 0 all industries, 1 other, 2 venture, 3 general. K2: 0 all industries.
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Domestic sector prices by category data
        
    Example:
        >>> df1, df2 = inquire_index_category_price(
        ...     fid_cond_mrkt_div_code='U',
        ...     fid_input_iscd='0001',
        ...     fid_cond_scr_div_code='20214',
        ...     fid_mrkt_cls_code='K',
        ...     fid_blng_cls_code='0'
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-index-category-price"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0001')")
        raise ValueError("fid_input_iscd is required. (e.g. '0001')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20214')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20214')")

    if not fid_mrkt_cls_code:
        logger.error("fid_mrkt_cls_code is required. (e.g. 'K')")
        raise ValueError("fid_mrkt_cls_code is required. (e.g. 'K')")

    if not fid_blng_cls_code:
        logger.error("fid_blng_cls_code is required. (e.g. '0')")
        raise ValueError("fid_blng_cls_code is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHPUP02140000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_MRKT_CLS_CODE": fid_mrkt_cls_code,
        "FID_BLNG_CLS_CODE": fid_blng_cls_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                current_data1 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe1 = pd.concat([dataframe1, current_data1],
                                       ignore_index=True) if dataframe1 is not None else current_data1
            else:
                dataframe1 = dataframe1 if dataframe1 is not None else pd.DataFrame()

        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                current_data2 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe2 = pd.concat([dataframe2, current_data2],
                                       ignore_index=True) if dataframe2 is not None else current_data2
            else:
                dataframe2 = dataframe2 if dataframe2 is not None else pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_index_category_price(
                fid_cond_mrkt_div_code,
                fid_input_iscd,
                fid_cond_scr_div_code,
                fid_mrkt_cls_code,
                fid_blng_cls_code,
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
# [Domestic Stocks] Sectors and Other > Daily domestic sector indices [v1_domestic-stock-065]
##############################################################################################

def inquire_index_daily_price(
        fid_period_div_code: str,  # FID Period code
        fid_cond_mrkt_div_code: str,  # FID Market filter code
        fid_input_iscd: str,  # FID Input stock code
        fid_input_date_1: str,  # FID Input date 1
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Daily domestic sector indices[v1_domestic-stock-065]
    Return daily domestic sector indices as a DataFrame.
    
    Args:
        fid_period_div_code (str): D for daily, W for weekly, or M for monthly.
        fid_cond_mrkt_div_code (str): Market code (sector U)
        fid_input_iscd (str): KOSPI (0001), KOSDAQ (1001), KOSPI 200 (2001), etc. See sector codes in the portal FAQ's domestic instrument downloads.
        fid_input_date_1 (str): Input date(e.g. 20240223)
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Daily domestic sector indices data
        
    Example:
        >>> df1, df2 = inquire_index_daily_price('D', 'U', '0001', '20240223')
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-index-daily-price"
    # Validate required parameters
    if not fid_period_div_code:
        logger.error("fid_period_div_code is required. (e.g. 'D')")
        raise ValueError("fid_period_div_code is required. (e.g. 'D')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0001')")
        raise ValueError("fid_input_iscd is required. (e.g. '0001')")

    if not fid_input_date_1:
        logger.error("fid_input_date_1 is required. (e.g. '20240223')")
        raise ValueError("fid_input_date_1 is required. (e.g. '20240223')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHPUP02120000"

    params = {
        "FID_PERIOD_DIV_CODE": fid_period_div_code,
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_DATE_1": fid_input_date_1,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                current_data1 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe1 = pd.concat([dataframe1, current_data1],
                                       ignore_index=True) if dataframe1 is not None else current_data1
            else:
                dataframe1 = pd.DataFrame() if dataframe1 is None else dataframe1

        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                current_data2 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe2 = pd.concat([dataframe2, current_data2],
                                       ignore_index=True) if dataframe2 is not None else current_data2
            else:
                dataframe2 = pd.DataFrame() if dataframe2 is None else dataframe2

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_index_daily_price(
                fid_period_div_code,
                fid_cond_mrkt_div_code,
                fid_input_iscd,
                fid_input_date_1,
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
# [Domestic Stocks] Sectors and Other > Current domestic sector indices [v1_domestic-stock-063]
##############################################################################################

def inquire_index_price(
        fid_cond_mrkt_div_code: str,  # FID Market filter code
        fid_input_iscd: str,  # FID Input stock code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Current domestic sector indices[v1_domestic-stock-063]
    Return current domestic sector indices as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): sector(U)
        fid_input_iscd (str): KOSPI (0001), KOSDAQ (1001), KOSPI 200 (2001), etc. See sector codes in the portal FAQ's domestic instrument downloads.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Current domestic sector indices data
        
    Example:
        >>> df = inquire_index_price("U", "0001")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-index-price"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0001')")
        raise ValueError("fid_input_iscd is required. (e.g. '0001')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID
    tr_id = "FHPUP02100000"

    # Set the request parameters
    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process data after a successful API call
    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge with the existing DataFrame
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_index_price(
                fid_cond_mrkt_div_code,
                fid_input_iscd,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Log any API call failure
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Sectors and Other > Intraday domestic sector indices (seconds)[domestic-stock-064]
##############################################################################################

def inquire_index_tickprice(
        fid_input_iscd: str,  # Input stock code
        fid_cond_mrkt_div_code: str,  # Market classification code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Intraday domestic sector indices (seconds)[domestic-stock-064]
    Return intraday domestic sector indices (seconds) as a DataFrame.
    
    Args:
        fid_input_iscd (str): 0001:exchange, 1001:KOSDAQ, 2001:KOSPI200, 3003:KSQ150
        fid_cond_mrkt_div_code (str): Market code (sector U)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Second-by-second domestic sector index values
        
    Example:
        >>> df = inquire_index_tickprice('0001', 'U')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-index-tickprice"
    # Validate required parameters
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0001')")
        raise ValueError("fid_input_iscd is required. (e.g. '0001')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPUP02110100"

    params = {
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return inquire_index_tickprice(
                fid_input_iscd,
                fid_cond_mrkt_div_code,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Handle API errors
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Sectors and Other > Intraday domestic sector indices (minutes)[domestic-stock-119]
##############################################################################################

def inquire_index_timeprice(
        fid_input_hour_1: str,  # ?Input time 1
        fid_input_iscd: str,  # Input stock code
        fid_cond_mrkt_div_code: str,  # Market filter code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Intraday domestic sector indices (minutes)[domestic-stock-119]
    Return intraday domestic sector indices (minutes) as a DataFrame.
    
    Args:
        fid_input_hour_1 (str): Interval in seconds (60: 1 minute, 300: 5 minutes, 600: 10 minutes).
        fid_input_iscd (str): 0001:exchange, 1001:KOSDAQ, 2001:KOSPI200, 3003:KSQ150
        fid_cond_mrkt_div_code (str): Market code (sector U)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Minute-by-minute domestic sector index values
        
    Example:
        >>> df = inquire_index_timeprice("60", "0001", "U")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-index-timeprice"
    # Validate required parameters
    if not fid_input_hour_1:
        logger.error("fid_input_hour_1 is required. (e.g. '60')")
        raise ValueError("fid_input_hour_1 is required. (e.g. '60')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0001')")
        raise ValueError("fid_input_iscd is required. (e.g. '0001')")

    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPUP02110200"

    params = {
        "FID_INPUT_HOUR_1": fid_input_hour_1,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
    }

    # Call the API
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
            return inquire_index_timeprice(
                fid_input_hour_1,
                fid_input_iscd,
                fid_cond_mrkt_div_code,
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
# [Domestic Stocks] Basic Quotes > Stock trading activity by investor type[v1_domestic-stock-012]
##############################################################################################

def inquire_investor(
        env_dv: str,  # [Required] Trading environment
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code
        fid_input_iscd: str  # [Required] Input stock code
) -> pd.DataFrame:
    """
    Retrieve stock trading activity for individuals, foreign investors, institutions, and other investor groups.

    Notes:
    - Foreign investors include registered foreign investors and other foreign investors.
    - Same-day data is available after the market closes.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)

    Returns:
        pd.DataFrame: Stock trading activity by investor type data
        
    Example:
        >>> df = inquire_investor(env_dv="real", fid_cond_mrkt_div_code="J", fid_input_iscd="005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-investor"

    # Validate required parameters
    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHKST01010900"
    elif env_dv == "demo":
        tr_id = "FHKST01010900"
    else:
        raise ValueError("env_dv can only be real or demo")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        return pd.DataFrame(res.getBody().output)
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Daily investor trading activity by market [domestic-stock-075]
##############################################################################################

def inquire_investor_daily_by_market(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. U:sector)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 0001)
        fid_input_date_1: str,  # [Required] Input date 1 (e.g. 20250701)
        fid_input_iscd_1: str,  # [Required] Input stock code (e.g. KSP:KOSPI, KSQ:KOSDAQ)
        fid_input_date_2: str,  # [Required] Enter the same date as input date 1
        fid_input_iscd_2: str,  # [Required] Input stock code (e.g. Sector classification code)

) -> pd.DataFrame:
    """
    Daily investor trading activity by market API.
    This endpoint mirrors daily trends by market on screen [0404] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. U:sector)
        fid_input_iscd (str): [Required] Input stock code (e.g. 0001)
        fid_input_date_1 (str): [Required] Input date 1 (e.g. 20250701)
        fid_input_iscd_1 (str): [Required] Input stock code (e.g. KSP:KOSPI, KSQ:KOSDAQ)
        fid_input_date_2 (str): [Required] Enter the same date as input date 1
        fid_input_iscd_2 (str): [Required] Input stock code (e.g. Sector classification code)

    Returns:
        pd.DataFrame: Daily investor trading activity by market data
        
    Example:
        >>> df = inquire_investor_daily_by_market("U", "0001", "20250701", "KSP", "20250701", "0001")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-investor-daily-by-market"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'U')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '0001')")

    if fid_input_date_1 == "":
        raise ValueError("fid_input_date_1 is required (e.g. '20250701')")

    if fid_input_iscd_1 == "":
        raise ValueError("fid_input_iscd_1 is required (e.g. 'KSP')")

    if fid_input_date_2 == "":
        raise ValueError("fid_input_date_2 is required (e.g. '20250701')")

    if fid_input_iscd_2 == "":
        raise ValueError("fid_input_iscd_2 is required (e.g. 업종분류코드')")

    tr_id = "FHPTJ04040000"  # Daily investor trading activity by market

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,  # Market filter code
        "FID_INPUT_ISCD": fid_input_iscd,  # Input stock code
        "FID_INPUT_DATE_1": fid_input_date_1,  # Input date 1
        "FID_INPUT_ISCD_1": fid_input_iscd_1,  # Input stock code
        "FID_INPUT_DATE_2": fid_input_date_2,  # Input date 2
        "FID_INPUT_ISCD_2": fid_input_iscd_2,  # Input stock code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Intraday investor trading activity by market[v1_domestic-stock-074]
##############################################################################################

def inquire_investor_time_by_market(
        fid_input_iscd: str,  # [Required] Market
        fid_input_iscd_2: str  # [Required] Sector category
) -> pd.DataFrame:
    """
    Intraday investor trading activity by market API.
    This endpoint mirrors the top table of intraday market trends on screen [0403] in KIS eFriend Plus.
    
    Args:
        fid_input_iscd (str): [Required] Market
        fid_input_iscd_2 (str): [Required] Sector category
        
    Returns:
        pd.DataFrame: Investor trading trends by market.
        
    Example:
        >>> df = inquire_investor_time_by_market(fid_input_iscd="999", fid_input_iscd_2="S001")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-investor-time-by-market"

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required")

    if fid_input_iscd_2 == "":
        raise ValueError("fid_input_iscd_2 is required")

    tr_id = "FHPTJ04030000"

    params = {
        "FID_INPUT_ISCD": fid_input_iscd,  # Market
        "FID_INPUT_ISCD_2": fid_input_iscd_2  # Sector category
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Stock trading activity by brokerage[v1_domestic-stock-013]
##############################################################################################

def inquire_member(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:KRX)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 123456)
) -> pd.DataFrame:
    """
    Retrieve stock trading activity by exchange member firm.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)

    Returns:
        pd.DataFrame: Stock trading activity by brokerage data
        
    Example:
        >>> df = inquire_member(env_dv="real", fid_cond_mrkt_div_code="J", fid_input_iscd="005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-member"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "" or fid_cond_mrkt_div_code is None:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX')")

    if fid_input_iscd == "" or fid_input_iscd is None:
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHKST01010600"
    elif env_dv == "demo":
        tr_id = "FHKST01010600"
    else:
        raise ValueError("env_dv can only be real or demo")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame([res.getBody().output])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Brokerage trading activity by stock [domestic-stock-197]
##############################################################################################

def inquire_member_daily(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. stockJ)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 123456)
        fid_input_iscd_2: str,  # [Required] Brokerage code (e.g. Brokerage code see FAQ > Domestic stock information downloads > Brokerages)
        fid_input_date_1: str,  # [Required] Date input 1
        fid_input_date_2: str,  # [Required] Input date 2
        fid_sctn_cls_code: str = ""  # Data rank (initial value: "")
) -> pd.DataFrame:
    """
    Brokerage trading activity by stock API.
    This endpoint mirrors broker trading activity by stock on screen [0454] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)  
        fid_input_iscd_2 (str): [Required] Member firm code. See the member firm list in the FAQ's domestic instrument downloads.
        fid_input_date_1 (str): [Required] Date input 1
        fid_input_date_2 (str): [Required] Input date 2
        fid_sctn_cls_code (str): Data rank (initial value: "")

    Returns:
        pd.DataFrame: Brokerage trading activity by stock data
        
    Example:
        >>> df = inquire_member_daily(
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_input_iscd="005930", 
        ...     fid_input_iscd_2="00003",
        ...     fid_input_date_1="20240501",
        ...     fid_input_date_2="20240624"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-member-daily"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    if fid_input_iscd_2 == "":
        raise ValueError("fid_input_iscd_2 is required (e.g. '00003')")

    if fid_input_date_1 == "":
        raise ValueError("fid_input_date_1 is required")

    if fid_input_date_2 == "":
        raise ValueError("fid_input_date_2 is required")

    tr_id = "FHPST04540000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_ISCD_2": fid_input_iscd_2,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2,
        "FID_SCTN_CLS_CODE": fid_sctn_cls_code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Domestic stock after-hours quotes[domestic-stock-077]
##############################################################################################

def inquire_overtime_asking_price(
        fid_cond_mrkt_div_code: str,  # [Required] Market classification code (e.g. J:stock)
        fid_input_iscd: str,  # [Required] Stock symbol (e.g. 123456)
) -> pd.DataFrame:
    """
    Domestic stock after-hours quotes API. 
    This endpoint mirrors the order book on the after-hours quote screen [0230] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market classification code (e.g. J:stock)
        fid_input_iscd (str): [Required] Stock symbol (e.g. 123456)

    Returns:
        pd.DataFrame: Domestic stock after-hours quotes data
        
    Example:
        >>> df = inquire_overtime_asking_price("J", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-overtime-asking-price"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    tr_id = "FHPST02300400"  # Domestic stock after-hours quotes

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,  # Market classification code
        "FID_INPUT_ISCD": fid_input_iscd,  # Stock code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame([res.getBody().output])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Current domestic stock after-hours prices[domestic-stock-076]
##############################################################################################

def inquire_overtime_price(
        fid_cond_mrkt_div_code: str,  # [Required] Market classification code (e.g. J: stock)
        fid_input_iscd: str  # [Required] Stock symbol (e.g. 005930)
) -> pd.DataFrame:
    """
    Current domestic stock after-hours prices API. 
    This endpoint mirrors the upper-left section of the after-hours quote screen [0230] in KIS eFriend Plus.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market classification code (e.g. J: stock)
        fid_input_iscd (str): [Required] Stock symbol (e.g. 005930)

    Returns:
        pd.DataFrame: Current after-hours prices.
        
    Example:
        >>> df = inquire_overtime_price("J", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-overtime-price"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '005930')")

    tr_id = "FHPST02300000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output, index=[0])
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Daily aggregate P&L over a date range[v1_domestic-stock-052]
##############################################################################################

def inquire_period_profit(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        inqr_strt_dt: str,  # Query start date
        inqr_end_dt: str,  # Query end date
        sort_dvsn: str,  # Sort order (e.g. 00: newest first, 01: oldest first, 02: newest first)
        inqr_dvsn: str,  # Query type (e.g. 00)
        cblc_dvsn: str,  # Balance type (e.g. 00: all)
        pdno: str = "",  # Product code
        NK100: str = "",  # Pagination key (NK100)
        FK100: str = "",  # Pagination search context (FK100)
        tr_cont: str = "",  # Pagination flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Daily aggregate P&L over a date range API.
    This endpoint mirrors the daily view of trading P&L by period on screen [0856] in KIS eFriend Plus.
    
    Args:
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code
        inqr_strt_dt (str): [Required] Query start date
        inqr_end_dt (str): [Required] Query end date
        sort_dvsn (str): [Required] Sort order (00: newest first, 01: oldest first, 02: newest first)
        inqr_dvsn (str): [Required] Query type (00)
        cblc_dvsn (str): [Required] Balance type (00: all)
        pdno (str): Product code
        NK100 (str): Pagination key (NK100)
        FK100 (str): Pagination search context (FK100)
        tr_cont (str): Pagination flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Daily aggregate P&L over a date range data (output1, output2)
        
    Example:
        >>> df1, df2 = inquire_period_profit(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, inqr_strt_dt="20230101", inqr_end_dt="20240301", sort_dvsn="00", inqr_dvsn="00", cblc_dvsn="00")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-period-profit"

    # Validate required parameters
    if cano == "":
        raise ValueError("cano is required")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required")

    if inqr_strt_dt == "":
        raise ValueError("inqr_strt_dt is required")

    if inqr_end_dt == "":
        raise ValueError("inqr_end_dt is required")

    if sort_dvsn == "":
        raise ValueError("sort_dvsn is required (e.g. '00', '01', '02')")

    if inqr_dvsn == "":
        raise ValueError("inqr_dvsn is required (e.g. '00')")

    if cblc_dvsn == "":
        raise ValueError("cblc_dvsn is required (e.g. '00')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "TTTC8708R"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "INQR_STRT_DT": inqr_strt_dt,
        "INQR_END_DT": inqr_end_dt,
        "SORT_DVSN": sort_dvsn,
        "INQR_DVSN": inqr_dvsn,
        "CBLC_DVSN": cblc_dvsn,
        "PDNO": pdno,
        "CTX_AREA_FK100": FK100,
        "CTX_AREA_NK100": NK100
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 (array)
        current_data1 = pd.DataFrame(res.getBody().output1)
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 (object)
        current_data2 = pd.DataFrame(res.getBody().output2, index=[0])
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return inquire_period_profit(
                cano, acnt_prdt_cd, inqr_strt_dt, inqr_end_dt, sort_dvsn, inqr_dvsn, cblc_dvsn,
                pdno, NK100, FK100, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Trading P&L by stock over a date range[v1_domestic-stock-060]
##############################################################################################

def inquire_period_trade_profit(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        sort_dvsn: str,  # Sort order (00: newest, 01:oldest, 02:newest)
        inqr_strt_dt: str,  # Query start date
        inqr_end_dt: str,  # Query end date
        cblc_dvsn: str,  # Balance type (00: all)
        pdno: str = "",  # Product code
        NK100: str = "",  # Pagination key (NK100)
        FK100: str = "",  # Pagination search context (FK100)
        tr_cont: str = "",  # Pagination flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Trading P&L by stock over a date range API.
    This endpoint mirrors the per-stock view of trading P&L by period on screen [0856] in KIS eFriend Plus.
    
    Args:
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code
        sort_dvsn (str): [Required] Sort order (e.g. 00: newest, 01:oldest, 02:newest)
        inqr_strt_dt (str): [Required] Query start date
        inqr_end_dt (str): [Required] Query end date
        cblc_dvsn (str): [Required] Balance type (e.g. 00: all)
        pdno (str): Product code
        NK100 (str): Pagination key (NK100)
        FK100 (str): Pagination search context (FK100)
        tr_cont (str): Pagination flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Trading profit and loss for the period (output1 and output2).
        
    Example:
        >>> df1, df2 = inquire_period_trade_profit(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, sort_dvsn="02", inqr_strt_dt="20230216", inqr_end_dt="20240301", cblc_dvsn="00")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-period-trade-profit"

    if cano == "":
        raise ValueError("cano is required")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required")

    if sort_dvsn == "":
        raise ValueError("sort_dvsn is required (e.g. '00', '01', '02')")

    if inqr_strt_dt == "":
        raise ValueError("inqr_strt_dt is required")

    if inqr_end_dt == "":
        raise ValueError("inqr_end_dt is required")

    if cblc_dvsn == "":
        raise ValueError("cblc_dvsn is required (e.g. '00')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "TTTC8715R"  # Trading P&L by stock over a date range

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "SORT_DVSN": sort_dvsn,  # Sort order
        "INQR_STRT_DT": inqr_strt_dt,  # Query start date
        "INQR_END_DT": inqr_end_dt,  # Query end date
        "CBLC_DVSN": cblc_dvsn,  # Balance type
        "PDNO": pdno,  # Product code
        "CTX_AREA_FK100": FK100,  # Pagination search context (FK100)
        "CTX_AREA_NK100": NK100  # Pagination key (NK100)
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data1 = pd.DataFrame(res.getBody().output1)
        current_data2 = pd.DataFrame(res.getBody().output2, index=[0])

        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return inquire_period_trade_profit(
                cano, acnt_prdt_cd, sort_dvsn, inqr_strt_dt, inqr_end_dt, cblc_dvsn,
                pdno, NK100, FK100, "N", dataframe1, dataframe2, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Current stock quotes[v1_domestic-stock-008]
##############################################################################################

def inquire_price(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd: str  # [Required] Stock code such as 005930 (Samsung Electronics). For ETNs, prefix the six-digit code with Q.
) -> pd.DataFrame:
    """
    Retrieve a current stock quote. Use the WebSocket API for real-time quotes.

    See the Korea Investment & Securities GitHub repository for Python code that processes the security master file.
    https://github.com/koreainvestment/open-trading-api/tree/main/stocks_info
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Stock code, for example 005930 (Samsung Electronics). For ETNs, prefix the six-digit code with Q.

    Returns:
        pd.DataFrame: Current stock quotes data
        
    Example:
        >>> df = inquire_price("real", "J", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-price"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "" or fid_cond_mrkt_div_code is None:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX, NX:NXT, UN:통합')")

    if fid_input_iscd == "" or fid_input_iscd is None:
        raise ValueError("fid_input_iscd is required (e.g. '종목코드 (ex 005930 삼성전자), ETN은 종목코드 6자리 앞에 Q 입력 필수')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHKST01010100"
    elif env_dv == "demo":
        tr_id = "FHKST01010100"
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output, index=[0])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Current stock quotes (additional fields)[v1_domestic-stock-054]
##############################################################################################

def inquire_price_2(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_input_iscd: str,  # Input stock code
) -> pd.DataFrame:
    """
    Current stock quotes (additional fields) API.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Input stock code
        
    Returns:
        pd.DataFrame: Current stock quotes with additional fields
        
    Example:
        >>> df = inquire_price_2("J", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-price-2"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required")

    tr_id = "FHPST01010000"  # Current stock quotes (additional fields)

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,  # Market filter code
        "FID_INPUT_ISCD": fid_input_iscd,  # Input stock code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        return pd.DataFrame(res.getBody().output, index=[0])
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Available purchase amounts[v1_domestic-stock-007]
##############################################################################################

def inquire_psbl_order(
        env_dv: str,  # Trading environment
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        pdno: str,  # Product code
        ord_unpr: str,  # Order unit price
        ord_dvsn: str,  # Order type
        cma_evlu_amt_icld_yn: str,  # Include the CMA valuation
        ovrs_icld_yn: str  # Include overseas holdings
) -> pd.DataFrame:
    """
    Query buying power. 
    Live and paper accounts return one record per call.

    1) Check the available purchase amount.
    - Without unsettled credit, use nrcvb_buy_amt.
    - With unsettled credit, use max_buy_amt.

    2) Check the available purchase quantity.
    - For a full purchase of one stock, ORD_DVSN:00 (limit) excludes that stock's margin requirement from the quantity calculation. 
    Use ORD_DVSN:01 (market) to calculate the available quantity with the stock's margin requirement. 

    For a conditional limit or another specific order type such as IOC, use the same order type as the intended order.

    - Without unsettled credit, set ORD_DVSN:01 (market) or the intended order type (e.g. IOC) and check nrcvb_buy_qty.
    - With unsettled credit, set ORD_DVSN:01 (market) or the intended order type (e.g. IOC) and check max_buy_qty.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        cano (str): [Required] Account number (e.g. First eight digits of the account number (8-2 format))
        acnt_prdt_cd (str): [Required] Account product code (the last two digits in the 8-2 account format)
        pdno (str): [Required] Six-digit instrument code.
        ord_unpr (str): [Required] Order price per share.
        ord_dvsn (str): [Required] Order type (e.g. 01 : market order)
        cma_evlu_amt_icld_yn (str): [Required] Include the CMA valuation (e.g. Y)
        ovrs_icld_yn (str): [Required] Include overseas holdings (e.g. N)

    Returns:
        pd.DataFrame: Available purchase amounts data
        
    Example:
        >>> df = inquire_psbl_order(env_dv="real", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, pdno="005930", ord_unpr="55000", ord_dvsn="01", cma_evlu_amt_icld_yn="N", ovrs_icld_yn="N")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-psbl-order"

    # Validate required parameters
    if env_dv == "":
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if cano == "":
        raise ValueError("cano is required (e.g. '계좌번호 체계(8-2)의 앞 8자리')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '계좌번호 체계(8-2)의 뒤 2자리')")

    if pdno == "":
        raise ValueError("pdno is required (e.g. '종목번호(6자리)')")

    if ord_unpr == "":
        raise ValueError("ord_unpr is required (e.g. '1주당 가격')")

    if ord_dvsn == "":
        raise ValueError("ord_dvsn is required (e.g. '01 : 시장가')")

    if cma_evlu_amt_icld_yn == "":
        raise ValueError("cma_evlu_amt_icld_yn is required (e.g. 'Y')")

    if ovrs_icld_yn == "":
        raise ValueError("ovrs_icld_yn is required (e.g. 'N')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "TTTC8908R"
    elif env_dv == "demo":
        tr_id = "VTTC8908R"
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "PDNO": pdno,
        "ORD_UNPR": ord_unpr,
        "ORD_DVSN": ord_dvsn,
        "CMA_EVLU_AMT_ICLD_YN": cma_evlu_amt_icld_yn,
        "OVRS_ICLD_YN": ovrs_icld_yn
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        return pd.DataFrame(res.getBody().output, index=[0])
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Stock orders eligible for amendment or cancellation[v1_domestic-stock-004]
##############################################################################################

def inquire_psbl_rvsecncl(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        inqr_dvsn_1: str,  # Query type 1
        inqr_dvsn_2: str,  # Query type 2
        FK100: str = "",  # Pagination search context (FK100)
        NK100: str = "",  # Pagination key (NK100)
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Query stock orders eligible for amendment or cancellation. Each call returns up to 50 records, with further records available through pagination.

    Before submitting an amendment or cancellation, query the eligible orders endpoint and verify the eligible quantity in output.psbl_qty.
    
    Args:
        cano (str): [Required] Account number (e.g. First eight digits of the account number (8-2 format))
        acnt_prdt_cd (str): [Required] Account product code (the last two digits in the 8-2 account format)
        inqr_dvsn_1 (str): [Required] Query type 1 (0: by order, 1: by symbol).
        inqr_dvsn_2 (str): [Required] Query type 2 (e.g. 0: all, 1: sell, 2: buy)
        FK100 (str): Pagination search context (FK100)
        NK100 (str): Pagination key (NK100)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Stock orders eligible for amendment or cancellation data
        
    Example:
        >>> df = inquire_psbl_rvsecncl(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, inqr_dvsn_1="1", inqr_dvsn_2="0")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-psbl-rvsecncl"

    if cano == "":
        raise ValueError("cano is required (e.g. '계좌번호 체계(8-2)의 앞 8자리')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '계좌번호 체계(8-2)의 뒤 2자리')")

    if inqr_dvsn_1 == "":
        raise ValueError("inqr_dvsn_1 is required (e.g. '0: 주문, 1: 종목')")

    if inqr_dvsn_2 == "":
        raise ValueError("inqr_dvsn_2 is required (e.g. '0: 전체, 1: 매도, 2: 매수')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "TTTC0084R"  # Stock orders eligible for amendment or cancellation

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "INQR_DVSN_1": inqr_dvsn_1,  # Query type 1
        "INQR_DVSN_2": inqr_dvsn_2,  # Query type 2
        "CTX_AREA_FK100": FK100,  # Pagination search context (FK100)
        "CTX_AREA_NK100": NK100  # Pagination key (NK100)
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return inquire_psbl_rvsecncl(
                cano, acnt_prdt_cd, inqr_dvsn_1, inqr_dvsn_2, FK100, NK100, "N", dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Available sell quantity [domestic-stock-165]
##############################################################################################

def inquire_psbl_sell(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        pdno: str,  # Stock code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Orders and Accounts 
    Available sell quantity[domestic-stock-165]
    Return available sell quantity as a DataFrame.
    
    Args:
        cano (str): Account number
        acnt_prdt_cd (str): Account product code
        pdno (str): Code of the stock held, for example 000660.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Available sell quantity data
        
    Example:
        >>> df = inquire_psbl_sell("12345678", "01", "000660")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/inquire-psbl-sell"
    # Validate required parameters
    if not cano:
        logger.error("cano is required. (e.g. '12345678')")
        raise ValueError("cano is required. (e.g. '12345678')")

    if not acnt_prdt_cd:
        logger.error("acnt_prdt_cd is required. (e.g. '01')")
        raise ValueError("acnt_prdt_cd is required. (e.g. '01')")

    if not pdno:
        logger.error("pdno is required. (e.g. '000660')")
        raise ValueError("pdno is required. (e.g. '000660')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "TTTC8408R"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "PDNO": pdno,
    }

    # Call the API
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
            return inquire_psbl_sell(
                cano,
                acnt_prdt_cd,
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


##############################################################################################
# [Domestic Stocks] Basic Quotes > Historical one-minute stock bars [domestic-stock-213]
##############################################################################################

def inquire_time_dailychartprice(
        fid_cond_mrkt_div_code: str,  # Market classification code
        fid_input_iscd: str,  # Stock code
        fid_input_hour_1: str,  # Input time 1
        fid_input_date_1: str,  # Input date 1
        fid_pw_data_incu_yn: str = "N",  # Include historical data
        fid_fake_tick_incu_yn: str = ""  # Include synthetic bars
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve historical minute bars for a stock. 

    Live accounts return up to 120 records per call. 
    Use FID_INPUT_DATE_1 and FID_INPUT_HOUR_1 to query historical minute bars.

    Historical minute bars are available for the period retained by KIS, up to one year.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market classification code (e.g. J:stock,NX:NXT,UN:consolidated)
        fid_input_iscd (str): [Required] Stock symbol (e.g. 123456)
        fid_input_hour_1 (str): [Required] Input time 1 (e.g. 130000)
        fid_input_date_1 (str): [Required] Input date 1 (e.g. 20241023)
        fid_pw_data_incu_yn (str): Include historical data (default: "N")
        fid_fake_tick_incu_yn (str): Include synthetic bars (default: "")

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> output1, output2 = inquire_time_dailychartprice("J", "005930", "130000", "20241023")
        >>> print(output1)
        >>> print(output2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-time-dailychartprice"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J', 'NX', 'UN')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    if fid_input_hour_1 == "":
        raise ValueError("fid_input_hour_1 is required (e.g. '130000')")

    if fid_input_date_1 == "":
        raise ValueError("fid_input_date_1 is required (e.g. '20241023')")

    tr_id = "FHKST03010230"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_HOUR_1": fid_input_hour_1,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_PW_DATA_INCU_YN": fid_pw_data_incu_yn,
        "FID_FAKE_TICK_INCU_YN": fid_fake_tick_incu_yn
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 (object) -> DataFrame
        output1 = pd.DataFrame([res.getBody().output1])

        # output2 (array) -> DataFrame  
        output2 = pd.DataFrame(res.getBody().output2)

        return output1, output2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > One-minute sector bars[v1_domestic-stock-045]
##############################################################################################

def inquire_time_indexchartprice(
        fid_cond_mrkt_div_code: str,  # FID Market filter code
        fid_etc_cls_code: str,  # FID Other category code
        fid_input_iscd: str,  # FID Input stock code
        fid_input_hour_1: str,  # FID Input time 1
        fid_pw_data_incu_yn: str,  # FID Include historical data
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    One-minute sector bars[v1_domestic-stock-045]
    Return one-minute sector bars as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): FID Market filter code (e.g.: 'U')
        fid_etc_cls_code (str): Other category code (0: default, 1: market close, excluding after-hours).
        fid_input_iscd (str): Instrument code (0001: composite, 0002: large-cap stocks).
        fid_input_hour_1 (str): FID Input time 1 (e.g.: '30', '60', '600', '3600')
        fid_pw_data_incu_yn (str): Historical data flag (Y: include prior data, N: current day only).
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: One-minute sector bars data
        
    Example:
        >>> df1, df2 = inquire_time_indexchartprice(
        ...     fid_cond_mrkt_div_code='U',
        ...     fid_etc_cls_code='0',
        ...     fid_input_iscd='0001',
        ...     fid_input_hour_1='30',
        ...     fid_pw_data_incu_yn='Y'
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-time-indexchartprice"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'U')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'U')")

    if not fid_etc_cls_code:
        logger.error("fid_etc_cls_code is required. (e.g. '0')")
        raise ValueError("fid_etc_cls_code is required. (e.g. '0')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0001')")
        raise ValueError("fid_input_iscd is required. (e.g. '0001')")

    if not fid_input_hour_1:
        logger.error("fid_input_hour_1 is required. (e.g. '30')")
        raise ValueError("fid_input_hour_1 is required. (e.g. '30')")

    if not fid_pw_data_incu_yn:
        logger.error("fid_pw_data_incu_yn is required. (e.g. 'Y')")
        raise ValueError("fid_pw_data_incu_yn is required. (e.g. 'Y')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHKUP03500200"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_ETC_CLS_CODE": fid_etc_cls_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_HOUR_1": fid_input_hour_1,
        "FID_PW_DATA_INCU_YN": fid_pw_data_incu_yn,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 can be a single object and output2 an array
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating a DataFrame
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
        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 can be a single object and output2 an array
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating a DataFrame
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
                fid_etc_cls_code,
                fid_input_iscd,
                fid_input_hour_1,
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
# [Domestic Stocks] Basic Quotes > Intraday one-minute stock bars[v1_domestic-stock-022]
##############################################################################################

def inquire_time_itemchartprice(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 123456)
        fid_input_hour_1: str,  # [Required] Input time 1 (e.g. Input time)
        fid_pw_data_incu_yn: str,  # [Required] Include historical data
        fid_etc_cls_code: str = ""  # [Required] Other category code
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retrieve today's stock minute bars. 
    Live and paper accounts return up to 30 records per call.

    The endpoint provides minute bars for the current trading day only.

    If input > FID_INPUT_HOUR_1 is in the future, the query uses the current price.
    For example, submitting 113000 at 10:00 returns the 10:00 value for the range from 10:00 to 11:30.

    Until the first trade of a bar, the first output2 entry reports the previous bar's executed volume in cntg_vol. 
    When the first trade occurs, the previous bar's volume moves to the second entry and the first entry shows the updated volume.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)
        fid_input_hour_1 (str): [Required] Input time 1 (e.g. Input time)
        fid_pw_data_incu_yn (str): [Required] Include historical data
        fid_etc_cls_code (str): [Required] Other category code

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> output1, output2 = inquire_time_itemchartprice(env_dv="real", fid_cond_mrkt_div_code="J", fid_input_iscd="005930", fid_input_hour_1="093000", fid_pw_data_incu_yn="Y")
        >>> print(output1)
        >>> print(output2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "" or fid_cond_mrkt_div_code is None:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX, NX:NXT, UN:통합')")

    if fid_input_iscd == "" or fid_input_iscd is None:
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    if fid_input_hour_1 == "" or fid_input_hour_1 is None:
        raise ValueError("fid_input_hour_1 is required (e.g. '입력시간')")

    if fid_pw_data_incu_yn == "" or fid_pw_data_incu_yn is None:
        raise ValueError("fid_pw_data_incu_yn is required")

    # Use the same transaction ID for live and paper accounts.
    if env_dv == "real" or env_dv == "demo":
        tr_id = "FHKST03010200"
    else:
        raise ValueError("env_dv can only be real or demo")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_HOUR_1": fid_input_hour_1,
        "FID_PW_DATA_INCU_YN": fid_pw_data_incu_yn,
        "FID_ETC_CLS_CODE": fid_etc_cls_code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 (object) -> DataFrame (one row)
        output1_data = pd.DataFrame(res.getBody().output1, index=[0])

        # output2 (array) -> DataFrame (multiple rows)
        output2_data = pd.DataFrame(res.getBody().output2)

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Intraday stock executions[v1_domestic-stock-023]
##############################################################################################

def inquire_time_itemconclusion(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd: str,  # [Required] Input stock code
        fid_input_hour_1: str  # [Required] Input time 1
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Intraday stock executions API.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (J:KRX, NX:NXT, UN:consolidated)
        fid_input_iscd (str): [Required] Input stock code
        fid_input_hour_1 (str): [Required] Input time 1

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> df1, df2 = inquire_time_itemconclusion("real", "U", "0001", "115959")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-time-itemconclusion"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "" or fid_cond_mrkt_div_code is None:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:KRX, NX:NXT, UN:통합')")

    if fid_input_iscd == "" or fid_input_iscd is None:
        raise ValueError("fid_input_iscd is required (e.g. '입력 종목코드')")

    if fid_input_hour_1 == "" or fid_input_hour_1 is None:
        raise ValueError("fid_input_hour_1 is required (e.g. '입력 시간1')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHPST01060000"
    elif env_dv == "demo":
        tr_id = "FHPST01060000"
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_HOUR_1": fid_input_hour_1
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # Process output1 (object -> DataFrame)
        output1_data = pd.DataFrame([res.getBody().output1])

        # Process output2 (object -> DataFrame)  
        output2_data = pd.DataFrame(res.getBody().output2)

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > After-hours stock executions[v1_domestic-stock-025]
##############################################################################################

def inquire_time_overtimeconclusion(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:stock/ETF/ETN)
        fid_input_iscd: str,  # [Required] Instrument code (e.g. 123456). ETN codes start with Q (e.g. Q500001).
        fid_hour_cls_code: str  # [Required] Contribution category code (1: after-hours).
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    After-hours stock executions API.
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:stock/ETF/ETN)
        fid_input_iscd (str): [Required] Instrument code (e.g. 123456). ETN codes start with Q (e.g. Q500001).
        fid_hour_cls_code (str): [Required] Contribution category code (1: after-hours).

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> output1, output2 = inquire_time_overtimeconclusion("real", "J", "005930", "1")
        >>> print(output1)
        >>> print(output2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-time-overtimeconclusion"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if fid_cond_mrkt_div_code == "" or fid_cond_mrkt_div_code is None:
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J:주식/ETF/ETN')")

    if fid_input_iscd == "" or fid_input_iscd is None:
        raise ValueError("fid_input_iscd is required (e.g. '123456(ETN의 경우 Q로 시작 Q500001)')")

    if fid_hour_cls_code == "" or fid_hour_cls_code is None:
        raise ValueError("fid_hour_cls_code is required (e.g. '1: 시간외')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "FHPST02310000"
    elif env_dv == "demo":
        tr_id = "FHPST02310000"
    else:
        raise ValueError("env_dv can only be 'real' or 'demo'")

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_HOUR_CLS_CODE": fid_hour_cls_code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 (object) -> DataFrame
        output1_data = pd.DataFrame(res.getBody().output1, index=[0])

        # output2 (array) -> DataFrame  
        output2_data = pd.DataFrame(res.getBody().output2)

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Volatility interruption (VI) status[v1_domestic-stock-055]
##############################################################################################

def inquire_vi_status(
        fid_div_cls_code: str,  # FID Classification code
        fid_cond_scr_div_code: str,  # FID Screen filter code
        fid_mrkt_cls_code: str,  # FID Market code
        fid_input_iscd: str,  # FID Input stock code
        fid_rank_sort_cls_code: str,  # FID Ranking sort code
        fid_input_date_1: str,  # FID Input date 1
        fid_trgt_cls_code: str,  # FID Inclusion filter code
        fid_trgt_exls_cls_code: str,  # FID Exclusion filter code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Volatility interruption (VI) status[v1_domestic-stock-055]
    Return volatility interruption (VI) status as a DataFrame.
    
    Args:
        fid_div_cls_code (str): 0 all, 1 upward, 2 downward.
        fid_cond_scr_div_code (str): 20139
        fid_mrkt_cls_code (str): 0:all K:exchange Q:KOSDAQ
        fid_input_iscd (str): Stock code
        fid_rank_sort_cls_code (str): 0 all, 1 static, 2 dynamic, 3 static and dynamic.
        fid_input_date_1 (str): Business day.
        fid_trgt_cls_code (str): Inclusion filter code
        fid_trgt_exls_cls_code (str): Exclusion filter code
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Volatility interruption (VI) status data
        
    Example:
        >>> df = inquire_vi_status(
        ...     fid_div_cls_code="0",
        ...     fid_cond_scr_div_code="20139",
        ...     fid_mrkt_cls_code="0",
        ...     fid_input_iscd="005930",
        ...     fid_rank_sort_cls_code="0",
        ...     fid_input_date_1="20240126",
        ...     fid_trgt_cls_code="",
        ...     fid_trgt_exls_cls_code=""
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/inquire-vi-status"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters and skip fields that may be blank
    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20139')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20139')")

    if not fid_mrkt_cls_code:
        logger.error("fid_mrkt_cls_code is required. (e.g. '0')")
        raise ValueError("fid_mrkt_cls_code is required. (e.g. '0')")

    if not fid_rank_sort_cls_code:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '0')")
        raise ValueError("fid_rank_sort_cls_code is required. (e.g. '0')")

    if not fid_input_date_1:
        logger.error("fid_input_date_1 is required. (e.g. '20200420')")
        raise ValueError("fid_input_date_1 is required. (e.g. '20200420')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST01390000"

    params = {
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_MRKT_CLS_CODE": fid_mrkt_cls_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_TRGT_CLS_CODE": fid_trgt_cls_code,
        "FID_TRGT_EXLS_CLS_CODE": fid_trgt_exls_cls_code,
    }

    # Call the API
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
            return inquire_vi_status(
                fid_div_cls_code,
                fid_cond_scr_div_code,
                fid_mrkt_cls_code,
                fid_input_iscd,
                fid_rank_sort_cls_code,
                fid_input_date_1,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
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
# [Domestic Stocks] Orders and Accounts > Consolidated stock margin [domestic-stock-191]
##############################################################################################

def intgr_margin(
        cano: str,  # [Required] Account number (e.g. 12345678)
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 01)
        cma_evlu_amt_icld_yn: str,  # [Required] Include the CMA valuation (e.g. Y: include, N: exclude)
        wcrc_frcr_dvsn_cd: str,  # [Required] KRW or foreign currency code (e.g. 01: in foreign currency, 02: in KRW)
        fwex_ctrt_frcr_dvsn_cd: str  # [Required] Currency code for the forward contract (e.g. 01: in foreign currency, 02: in KRW)
) -> pd.DataFrame:
    """
    Consolidated stock margin API.
    This endpoint mirrors consolidated margin on screen [0867] in KIS eFriend Plus.

    The screen summarizes domestic and overseas buying power for standard accounts and accounts enrolled in consolidated margin.
    Use Overseas Stocks > Orders / Account > Overseas Margin by Currency for a country-level margin breakdown.
    
    Args:
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01)
        cma_evlu_amt_icld_yn (str): [Required] Include the CMA valuation (e.g. Y: include, N: exclude)
        wcrc_frcr_dvsn_cd (str): [Required] KRW or foreign currency code (e.g. 01: in foreign currency, 02: in KRW)
        fwex_ctrt_frcr_dvsn_cd (str): [Required] Currency code for the forward contract (e.g. 01: in foreign currency, 02: in KRW)

    Returns:
        pd.DataFrame: Consolidated stock margin data
        
    Example:
        >>> df = intgr_margin(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, cma_evlu_amt_icld_yn="N", wcrc_frcr_dvsn_cd="01", fwex_ctrt_frcr_dvsn_cd="01")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/intgr-margin"

    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '01')")

    if cma_evlu_amt_icld_yn == "":
        raise ValueError("cma_evlu_amt_icld_yn is required (e.g. 'Y' or 'N')")

    if wcrc_frcr_dvsn_cd == "":
        raise ValueError("wcrc_frcr_dvsn_cd is required (e.g. '01' or '02')")

    if fwex_ctrt_frcr_dvsn_cd == "":
        raise ValueError("fwex_ctrt_frcr_dvsn_cd is required (e.g. '01' or '02')")

    tr_id = "TTTC0869R"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "CMA_EVLU_AMT_ICLD_YN": cma_evlu_amt_icld_yn,
        "WCRC_FRCR_DVSN_CD": wcrc_frcr_dvsn_cd,
        "FWEX_CTRT_FRCR_DVSN_CD": fwex_ctrt_frcr_dvsn_cd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame([res.getBody().output])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Watchlist groups [domestic-stock-204]
##############################################################################################

def intstock_grouplist(
        type: str,  # [Required] Watchlist category code (e.g. 1)
        fid_etc_cls_code: str,  # [Required] FID Other category code (e.g. 00)
        user_id: str  # [Required] User ID
) -> pd.DataFrame:
    """
    Watchlist groups API.
    To get watchlist quotes, look up the groups first, then the securities in a group, and finally call the multi-symbol quote endpoint.

    A single request can retrieve quotes for up to 30 securities.

    See the Korea Investment & Securities GitHub repository for a Python example that retrieves multiple watchlist quotes.
    https://github.com/koreainvestment/open-trading-api/blob/main/rest/interest_stocks_price.py
    
    Args:
        type (str): [Required] Watchlist category code (e.g. 1)
        fid_etc_cls_code (str): [Required] FID Other category code (e.g. 00)
        user_id (str): [Required] User ID

    Returns:
        pd.DataFrame: Watchlist group information.
        
    Example:
        >>> df = intstock_grouplist(type="1", fid_etc_cls_code="00", user_id=trenv.my_htsid)
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/intstock-grouplist"

    if type == "":
        raise ValueError("type is required (e.g. '1')")

    if fid_etc_cls_code == "":
        raise ValueError("fid_etc_cls_code is required (e.g. '00')")

    if user_id == "":
        raise ValueError("user_id is required")

    tr_id = "HHKCM113004C7"  # Watchlist groups

    params = {
        "TYPE": type,  # Watchlist category code
        "FID_ETC_CLS_CODE": fid_etc_cls_code,  # FID Other category code
        "USER_ID": user_id  # User ID
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output2)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Quotes for multiple watchlist stocks [domestic-stock-205]
##############################################################################################

def intstock_multprice(
        fid_cond_mrkt_div_code_1: str,  # [Required] Market filter code 1 (e.g. J)
        fid_input_iscd_1: str,  # [Required] Input stock code 1 (e.g. 123456)
        fid_cond_mrkt_div_code_2: Optional[str] = None,  # Market filter code 2
        fid_input_iscd_2: Optional[str] = None,  # Input stock code 2
        fid_cond_mrkt_div_code_3: Optional[str] = None,  # Market filter code 3
        fid_input_iscd_3: Optional[str] = None,  # Input stock code 3
        fid_cond_mrkt_div_code_4: Optional[str] = None,  # Market filter code 4
        fid_input_iscd_4: Optional[str] = None,  # Input stock code 4
        fid_cond_mrkt_div_code_5: Optional[str] = None,  # Market filter code 5
        fid_input_iscd_5: Optional[str] = None,  # Input stock code 5
        fid_cond_mrkt_div_code_6: Optional[str] = None,  # Market filter code 6
        fid_input_iscd_6: Optional[str] = None,  # Input stock code 6
        fid_cond_mrkt_div_code_7: Optional[str] = None,  # Market filter code 7
        fid_input_iscd_7: Optional[str] = None,  # Input stock code 7
        fid_cond_mrkt_div_code_8: Optional[str] = None,  # Market filter code 8
        fid_input_iscd_8: Optional[str] = None,  # Input stock code 8
        fid_cond_mrkt_div_code_9: Optional[str] = None,  # Market filter code 9
        fid_input_iscd_9: Optional[str] = None,  # Input stock code 9
        fid_cond_mrkt_div_code_10: Optional[str] = None,  # Market filter code 10
        fid_input_iscd_10: Optional[str] = None,  # Input stock code 10
        fid_cond_mrkt_div_code_11: Optional[str] = None,  # Market filter code 11
        fid_input_iscd_11: Optional[str] = None,  # Input stock code 11
        fid_cond_mrkt_div_code_12: Optional[str] = None,  # Market filter code 12
        fid_input_iscd_12: Optional[str] = None,  # Input stock code 12
        fid_cond_mrkt_div_code_13: Optional[str] = None,  # Market filter code 13
        fid_input_iscd_13: Optional[str] = None,  # Input stock code 13
        fid_cond_mrkt_div_code_14: Optional[str] = None,  # Market filter code 14
        fid_input_iscd_14: Optional[str] = None,  # Input stock code 14
        fid_cond_mrkt_div_code_15: Optional[str] = None,  # Market filter code 15
        fid_input_iscd_15: Optional[str] = None,  # Input stock code 15
        fid_cond_mrkt_div_code_16: Optional[str] = None,  # Market filter code 16
        fid_input_iscd_16: Optional[str] = None,  # Input stock code 16
        fid_cond_mrkt_div_code_17: Optional[str] = None,  # Market filter code 17
        fid_input_iscd_17: Optional[str] = None,  # Input stock code 17
        fid_cond_mrkt_div_code_18: Optional[str] = None,  # Market filter code 18
        fid_input_iscd_18: Optional[str] = None,  # Input stock code 18
        fid_cond_mrkt_div_code_19: Optional[str] = None,  # Market filter code 19
        fid_input_iscd_19: Optional[str] = None,  # Input stock code 19
        fid_cond_mrkt_div_code_20: Optional[str] = None,  # Market filter code 20
        fid_input_iscd_20: Optional[str] = None,  # Input stock code 20
        fid_cond_mrkt_div_code_21: Optional[str] = None,  # Market filter code 21
        fid_input_iscd_21: Optional[str] = None,  # Input stock code 21
        fid_cond_mrkt_div_code_22: Optional[str] = None,  # Market filter code 22
        fid_input_iscd_22: Optional[str] = None,  # Input stock code 22
        fid_cond_mrkt_div_code_23: Optional[str] = None,  # Market filter code 23
        fid_input_iscd_23: Optional[str] = None,  # Input stock code 23
        fid_cond_mrkt_div_code_24: Optional[str] = None,  # Market filter code 24
        fid_input_iscd_24: Optional[str] = None,  # Input stock code 24
        fid_cond_mrkt_div_code_25: Optional[str] = None,  # Market filter code 25
        fid_input_iscd_25: Optional[str] = None,  # Input stock code 25
        fid_cond_mrkt_div_code_26: Optional[str] = None,  # Market filter code 26
        fid_input_iscd_26: Optional[str] = None,  # Input stock code 26
        fid_cond_mrkt_div_code_27: Optional[str] = None,  # Market filter code 27
        fid_input_iscd_27: Optional[str] = None,  # Input stock code 27
        fid_cond_mrkt_div_code_28: Optional[str] = None,  # Market filter code 28
        fid_input_iscd_28: Optional[str] = None,  # Input stock code 28
        fid_cond_mrkt_div_code_29: Optional[str] = None,  # Market filter code 29
        fid_input_iscd_29: Optional[str] = None,  # Input stock code 29
        fid_cond_mrkt_div_code_30: Optional[str] = None,  # Market filter code 30
        fid_input_iscd_30: Optional[str] = None  # Input stock code 30
) -> pd.DataFrame:
    """
    Quotes for multiple watchlist stocks API.
    To get watchlist quotes, look up the groups first, then the securities in a group, and finally call the multi-symbol quote endpoint.

    A single request can retrieve quotes for up to 30 securities.
    Pass the symbols from the group listing to query quotes for up to 30 symbols. See the example below.
    . fid_mrkt_cls_code(Market) → FID_COND_MRKT_DIV_CODE_1
    . jong_code(Stock code) 1 → FID_INPUT_ISCD_1
    ...

    See the Korea Investment & Securities GitHub repository for a Python example that retrieves multiple watchlist quotes.
    https://github.com/koreainvestment/open-trading-api/blob/main/rest/interest_stocks_price.py
    
    Args:
        fid_cond_mrkt_div_code_1 (str): [Required] Market filter code 1 (e.g. J:KRX, NX:NXT)
        fid_input_iscd_1 (str): [Required] Input stock code 1 (e.g. 123456)
        fid_cond_mrkt_div_code_2 (Optional[str]): Market filter code 2
        fid_input_iscd_2 (Optional[str]): Input stock code 2
        fid_cond_mrkt_div_code_3 (Optional[str]): Market filter code 3
        fid_input_iscd_3 (Optional[str]): Input stock code 3
        fid_cond_mrkt_div_code_4 (Optional[str]): Market filter code 4
        fid_input_iscd_4 (Optional[str]): Input stock code 4
        fid_cond_mrkt_div_code_5 (Optional[str]): Market filter code 5
        fid_input_iscd_5 (Optional[str]): Input stock code 5
        fid_cond_mrkt_div_code_6 (Optional[str]): Market filter code 6
        fid_input_iscd_6 (Optional[str]): Input stock code 6
        fid_cond_mrkt_div_code_7 (Optional[str]): Market filter code 7
        fid_input_iscd_7 (Optional[str]): Input stock code 7
        fid_cond_mrkt_div_code_8 (Optional[str]): Market filter code 8
        fid_input_iscd_8 (Optional[str]): Input stock code 8
        fid_cond_mrkt_div_code_9 (Optional[str]): Market filter code 9
        fid_input_iscd_9 (Optional[str]): Input stock code 9
        fid_cond_mrkt_div_code_10 (Optional[str]): Market filter code 10
        fid_input_iscd_10 (Optional[str]): Input stock code 10
        fid_cond_mrkt_div_code_11 (Optional[str]): Market filter code 11
        fid_input_iscd_11 (Optional[str]): Input stock code 11
        fid_cond_mrkt_div_code_12 (Optional[str]): Market filter code 12
        fid_input_iscd_12 (Optional[str]): Input stock code 12
        fid_cond_mrkt_div_code_13 (Optional[str]): Market filter code 13
        fid_input_iscd_13 (Optional[str]): Input stock code 13
        fid_cond_mrkt_div_code_14 (Optional[str]): Market filter code 14
        fid_input_iscd_14 (Optional[str]): Input stock code 14
        fid_cond_mrkt_div_code_15 (Optional[str]): Market filter code 15
        fid_input_iscd_15 (Optional[str]): Input stock code 15
        fid_cond_mrkt_div_code_16 (Optional[str]): Market filter code 16
        fid_input_iscd_16 (Optional[str]): Input stock code 16
        fid_cond_mrkt_div_code_17 (Optional[str]): Market filter code 17
        fid_input_iscd_17 (Optional[str]): Input stock code 17
        fid_cond_mrkt_div_code_18 (Optional[str]): Market filter code 18
        fid_input_iscd_18 (Optional[str]): Input stock code 18
        fid_cond_mrkt_div_code_19 (Optional[str]): Market filter code 19
        fid_input_iscd_19 (Optional[str]): Input stock code 19
        fid_cond_mrkt_div_code_20 (Optional[str]): Market filter code 20
        fid_input_iscd_20 (Optional[str]): Input stock code 20
        fid_cond_mrkt_div_code_21 (Optional[str]): Market filter code 21
        fid_input_iscd_21 (Optional[str]): Input stock code 21
        fid_cond_mrkt_div_code_22 (Optional[str]): Market filter code 22
        fid_input_iscd_22 (Optional[str]): Input stock code 22
        fid_cond_mrkt_div_code_23 (Optional[str]): Market filter code 23
        fid_input_iscd_23 (Optional[str]): Input stock code 23
        fid_cond_mrkt_div_code_24 (Optional[str]): Market filter code 24
        fid_input_iscd_24 (Optional[str]): Input stock code 24
        fid_cond_mrkt_div_code_25 (Optional[str]): Market filter code 25
        fid_input_iscd_25 (Optional[str]): Input stock code 25
        fid_cond_mrkt_div_code_26 (Optional[str]): Market filter code 26
        fid_input_iscd_26 (Optional[str]): Input stock code 26
        fid_cond_mrkt_div_code_27 (Optional[str]): Market filter code 27
        fid_input_iscd_27 (Optional[str]): Input stock code 27
        fid_cond_mrkt_div_code_28 (Optional[str]): Market filter code 28
        fid_input_iscd_28 (Optional[str]): Input stock code 28
        fid_cond_mrkt_div_code_29 (Optional[str]): Market filter code 29
        fid_input_iscd_29 (Optional[str]): Input stock code 29
        fid_cond_mrkt_div_code_30 (Optional[str]): Market filter code 30
        fid_input_iscd_30 (Optional[str]): Input stock code 30

    Returns:
        pd.DataFrame: Quotes for multiple watchlist symbols.
        
    Example:
        >>> df = intstock_multprice(fid_cond_mrkt_div_code_1="J", fid_input_iscd_1="419530")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/intstock-multprice"

    if fid_cond_mrkt_div_code_1 == "":
        raise ValueError("fid_cond_mrkt_div_code_1 is required (e.g. 'J')")

    if fid_input_iscd_1 == "":
        raise ValueError("fid_input_iscd_1 is required (e.g. '123456')")

    tr_id = "FHKST11300006"  # Quotes for multiple watchlist stocks

    params = {
        "FID_COND_MRKT_DIV_CODE_1": fid_cond_mrkt_div_code_1,
        "FID_INPUT_ISCD_1": fid_input_iscd_1
    }

    # Process optional parameters
    if fid_cond_mrkt_div_code_2 is not None:
        params["FID_COND_MRKT_DIV_CODE_2"] = fid_cond_mrkt_div_code_2
    if fid_input_iscd_2 is not None:
        params["FID_INPUT_ISCD_2"] = fid_input_iscd_2
    if fid_cond_mrkt_div_code_3 is not None:
        params["FID_COND_MRKT_DIV_CODE_3"] = fid_cond_mrkt_div_code_3
    if fid_input_iscd_3 is not None:
        params["FID_INPUT_ISCD_3"] = fid_input_iscd_3
    if fid_cond_mrkt_div_code_4 is not None:
        params["FID_COND_MRKT_DIV_CODE_4"] = fid_cond_mrkt_div_code_4
    if fid_input_iscd_4 is not None:
        params["FID_INPUT_ISCD_4"] = fid_input_iscd_4
    if fid_cond_mrkt_div_code_5 is not None:
        params["FID_COND_MRKT_DIV_CODE_5"] = fid_cond_mrkt_div_code_5
    if fid_input_iscd_5 is not None:
        params["FID_INPUT_ISCD_5"] = fid_input_iscd_5
    if fid_cond_mrkt_div_code_6 is not None:
        params["FID_COND_MRKT_DIV_CODE_6"] = fid_cond_mrkt_div_code_6
    if fid_input_iscd_6 is not None:
        params["FID_INPUT_ISCD_6"] = fid_input_iscd_6
    if fid_cond_mrkt_div_code_7 is not None:
        params["FID_COND_MRKT_DIV_CODE_7"] = fid_cond_mrkt_div_code_7
    if fid_input_iscd_7 is not None:
        params["FID_INPUT_ISCD_7"] = fid_input_iscd_7
    if fid_cond_mrkt_div_code_8 is not None:
        params["FID_COND_MRKT_DIV_CODE_8"] = fid_cond_mrkt_div_code_8
    if fid_input_iscd_8 is not None:
        params["FID_INPUT_ISCD_8"] = fid_input_iscd_8
    if fid_cond_mrkt_div_code_9 is not None:
        params["FID_COND_MRKT_DIV_CODE_9"] = fid_cond_mrkt_div_code_9
    if fid_input_iscd_9 is not None:
        params["FID_INPUT_ISCD_9"] = fid_input_iscd_9
    if fid_cond_mrkt_div_code_10 is not None:
        params["FID_COND_MRKT_DIV_CODE_10"] = fid_cond_mrkt_div_code_10
    if fid_input_iscd_10 is not None:
        params["FID_INPUT_ISCD_10"] = fid_input_iscd_10
    if fid_cond_mrkt_div_code_11 is not None:
        params["FID_COND_MRKT_DIV_CODE_11"] = fid_cond_mrkt_div_code_11
    if fid_input_iscd_11 is not None:
        params["FID_INPUT_ISCD_11"] = fid_input_iscd_11
    if fid_cond_mrkt_div_code_12 is not None:
        params["FID_COND_MRKT_DIV_CODE_12"] = fid_cond_mrkt_div_code_12
    if fid_input_iscd_12 is not None:
        params["FID_INPUT_ISCD_12"] = fid_input_iscd_12
    if fid_cond_mrkt_div_code_13 is not None:
        params["FID_COND_MRKT_DIV_CODE_13"] = fid_cond_mrkt_div_code_13
    if fid_input_iscd_13 is not None:
        params["FID_INPUT_ISCD_13"] = fid_input_iscd_13
    if fid_cond_mrkt_div_code_14 is not None:
        params["FID_COND_MRKT_DIV_CODE_14"] = fid_cond_mrkt_div_code_14
    if fid_input_iscd_14 is not None:
        params["FID_INPUT_ISCD_14"] = fid_input_iscd_14
    if fid_cond_mrkt_div_code_15 is not None:
        params["FID_COND_MRKT_DIV_CODE_15"] = fid_cond_mrkt_div_code_15
    if fid_input_iscd_15 is not None:
        params["FID_INPUT_ISCD_15"] = fid_input_iscd_15
    if fid_cond_mrkt_div_code_16 is not None:
        params["FID_COND_MRKT_DIV_CODE_16"] = fid_cond_mrkt_div_code_16
    if fid_input_iscd_16 is not None:
        params["FID_INPUT_ISCD_16"] = fid_input_iscd_16
    if fid_cond_mrkt_div_code_17 is not None:
        params["FID_COND_MRKT_DIV_CODE_17"] = fid_cond_mrkt_div_code_17
    if fid_input_iscd_17 is not None:
        params["FID_INPUT_ISCD_17"] = fid_input_iscd_17
    if fid_cond_mrkt_div_code_18 is not None:
        params["FID_COND_MRKT_DIV_CODE_18"] = fid_cond_mrkt_div_code_18
    if fid_input_iscd_18 is not None:
        params["FID_INPUT_ISCD_18"] = fid_input_iscd_18
    if fid_cond_mrkt_div_code_19 is not None:
        params["FID_COND_MRKT_DIV_CODE_19"] = fid_cond_mrkt_div_code_19
    if fid_input_iscd_19 is not None:
        params["FID_INPUT_ISCD_19"] = fid_input_iscd_19
    if fid_cond_mrkt_div_code_20 is not None:
        params["FID_COND_MRKT_DIV_CODE_20"] = fid_cond_mrkt_div_code_20
    if fid_input_iscd_20 is not None:
        params["FID_INPUT_ISCD_20"] = fid_input_iscd_20
    if fid_cond_mrkt_div_code_21 is not None:
        params["FID_COND_MRKT_DIV_CODE_21"] = fid_cond_mrkt_div_code_21
    if fid_input_iscd_21 is not None:
        params["FID_INPUT_ISCD_21"] = fid_input_iscd_21
    if fid_cond_mrkt_div_code_22 is not None:
        params["FID_COND_MRKT_DIV_CODE_22"] = fid_cond_mrkt_div_code_22
    if fid_input_iscd_22 is not None:
        params["FID_INPUT_ISCD_22"] = fid_input_iscd_22
    if fid_cond_mrkt_div_code_23 is not None:
        params["FID_COND_MRKT_DIV_CODE_23"] = fid_cond_mrkt_div_code_23
    if fid_input_iscd_23 is not None:
        params["FID_INPUT_ISCD_23"] = fid_input_iscd_23
    if fid_cond_mrkt_div_code_24 is not None:
        params["FID_COND_MRKT_DIV_CODE_24"] = fid_cond_mrkt_div_code_24
    if fid_input_iscd_24 is not None:
        params["FID_INPUT_ISCD_24"] = fid_input_iscd_24
    if fid_cond_mrkt_div_code_25 is not None:
        params["FID_COND_MRKT_DIV_CODE_25"] = fid_cond_mrkt_div_code_25
    if fid_input_iscd_25 is not None:
        params["FID_INPUT_ISCD_25"] = fid_input_iscd_25
    if fid_cond_mrkt_div_code_26 is not None:
        params["FID_COND_MRKT_DIV_CODE_26"] = fid_cond_mrkt_div_code_26
    if fid_input_iscd_26 is not None:
        params["FID_INPUT_ISCD_26"] = fid_input_iscd_26
    if fid_cond_mrkt_div_code_27 is not None:
        params["FID_COND_MRKT_DIV_CODE_27"] = fid_cond_mrkt_div_code_27
    if fid_input_iscd_27 is not None:
        params["FID_INPUT_ISCD_27"] = fid_input_iscd_27
    if fid_cond_mrkt_div_code_28 is not None:
        params["FID_COND_MRKT_DIV_CODE_28"] = fid_cond_mrkt_div_code_28
    if fid_input_iscd_28 is not None:
        params["FID_INPUT_ISCD_28"] = fid_input_iscd_28
    if fid_cond_mrkt_div_code_29 is not None:
        params["FID_COND_MRKT_DIV_CODE_29"] = fid_cond_mrkt_div_code_29
    if fid_input_iscd_29 is not None:
        params["FID_INPUT_ISCD_29"] = fid_input_iscd_29
    if fid_cond_mrkt_div_code_30 is not None:
        params["FID_COND_MRKT_DIV_CODE_30"] = fid_cond_mrkt_div_code_30
    if fid_input_iscd_30 is not None:
        params["FID_INPUT_ISCD_30"] = fid_input_iscd_30

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Stocks in a watchlist group [domestic-stock-203]
##############################################################################################

def intstock_stocklist_by_group(
        type: str,  # Watchlist category code (e.g. 1)
        user_id: str,  # User ID
        inter_grp_code: str,  # Watchlist group code (e.g. 001)
        fid_etc_cls_code: str,  # Other category code (e.g. 4)
        data_rank: str = "",  # Data rank
        inter_grp_name: str = "",  # Watchlist group name
        hts_kor_isnm: str = "",  # Korean stock name in HTS
        cntg_cls_code: str = ""  # Execution type code
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Look up the securities in a watchlist group.
    To get watchlist quotes, look up the groups first, then the securities in a group, and finally call the multi-symbol quote endpoint.

    A single request can retrieve quotes for up to 30 securities.

    See the Korea Investment & Securities GitHub repository for a Python example that retrieves multiple watchlist quotes.
    https://github.com/koreainvestment/open-trading-api/blob/main/rest/interest_stocks_price.py
    
    Args:
        type (str): [Required] Watchlist category code (e.g. 1)
        user_id (str): [Required] User ID
        inter_grp_code (str): [Required] Watchlist group code (e.g. 001)
        fid_etc_cls_code (str): [Required] Other category code (e.g. 4)
        data_rank (str): Data rank
        inter_grp_name (str): Watchlist group name
        hts_kor_isnm (str): Korean stock name in HTS
        cntg_cls_code (str): Execution type code

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: DataFrames for output1 and output2
        
    Example:
        >>> df1, df2 = intstock_stocklist_by_group(
        ...     type="1", user_id=trenv.my_htsid, inter_grp_code="001", fid_etc_cls_code="4"
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/intstock-stocklist-by-group"

    if type == "":
        raise ValueError("type is required (e.g. '1')")

    if user_id == "":
        raise ValueError("user_id is required")

    if inter_grp_code == "":
        raise ValueError("inter_grp_code is required (e.g. '001')")

    if fid_etc_cls_code == "":
        raise ValueError("fid_etc_cls_code is required (e.g. '4')")

    tr_id = "HHKCM113004C6"  # Stocks in a watchlist group

    params = {
        "TYPE": type,  # Watchlist category code
        "USER_ID": user_id,  # User ID
        "INTER_GRP_CODE": inter_grp_code,  # Watchlist group code
        "FID_ETC_CLS_CODE": fid_etc_cls_code,  # Other category code
        "DATA_RANK": data_rank,  # Data rank
        "INTER_GRP_NAME": inter_grp_name,  # Watchlist group name
        "HTS_KOR_ISNM": hts_kor_isnm,  # Korean stock name in HTS
        "CNTG_CLS_CODE": cntg_cls_code  # Execution type code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 create a DataFrame
        output1_data = pd.DataFrame([res.getBody().output1])

        # output2 create a DataFrame
        output2_data = pd.DataFrame(res.getBody().output2)

        logging.info("Data fetch complete.")
        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > Domestic stock recommendations by brokerage[domestic-stock-189]
##############################################################################################

def invest_opbysec(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_input_date_1: str,  # Date input 1
        fid_input_date_2: str,  # Input date 2
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Domestic stock recommendations by brokerage[domestic-stock-189]
    Return domestic stock recommendations by brokerage as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): J(Market code)
        fid_cond_scr_div_code (str): 16634(Primary key)
        fid_input_iscd (str): Brokerage member code. See the domestic symbol information download in the KIS Developers forum FAQ.
        fid_div_cls_code (str): 0 for all ratings, 1 for buy, 2 for neutral, and 3 for sell
        fid_input_date_1 (str): on or after the date
        fid_input_date_2 (str): ~ prior
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock recommendations by brokerage data
        
    Example:
        >>> df = invest_opbysec(
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="16634",
        ...     fid_input_iscd="005930",
        ...     fid_div_cls_code="0",
        ...     fid_input_date_1="20230101",
        ...     fid_input_date_2="20231231"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/invest-opbysec"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '16634')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '16634')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '005930')")
        raise ValueError("fid_input_iscd is required. (e.g. '005930')")

    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")

    if not fid_input_date_1:
        logger.error("fid_input_date_1 is required. (e.g. '20230101')")
        raise ValueError("fid_input_date_1 is required. (e.g. '20230101')")

    if not fid_input_date_2:
        logger.error("fid_input_date_2 is required. (e.g. '20231231')")
        raise ValueError("fid_input_date_2 is required. (e.g. '20231231')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID

    tr_id = "FHKST663400C0"

    # Set the request parameters
    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process the API response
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
            return invest_opbysec(
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_div_cls_code,
                fid_input_date_1,
                fid_input_date_2,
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
# [Domestic Stocks] Stock Information > Domestic stock recommendations[domestic-stock-188]
##############################################################################################

def invest_opinion(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_input_date_1: str,  # Date input 1
        fid_input_date_2: str,  # Input date 2
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Domestic stock recommendations[domestic-stock-188]
    Return domestic stock recommendations as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): J(Market code)
        fid_cond_scr_div_code (str): 16633(Primary key)
        fid_input_iscd (str): Security code (e.g. 005930 for Samsung Electronics)
        fid_input_date_1 (str): on or after the date(ex) 0020231113)
        fid_input_date_2 (str): ~ prior(ex) 0020240513)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock recommendations data
        
    Example:
        >>> df = invest_opinion(
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="16633",
        ...     fid_input_iscd="005930",
        ...     fid_input_date_1="20231113",
        ...     fid_input_date_2="20240513"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/invest-opinion"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '16633')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '16633')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '005930')")
        raise ValueError("fid_input_iscd is required. (e.g. '005930')")

    if not fid_input_date_1:
        logger.error("fid_input_date_1 is required. (e.g. '20231113')")
        raise ValueError("fid_input_date_1 is required. (e.g. '20231113')")

    if not fid_input_date_2:
        logger.error("fid_input_date_2 is required. (e.g. '20240513')")
        raise ValueError("fid_input_date_2 is required. (e.g. '20240513')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID

    tr_id = "FHKST663300C0"

    # Set the request parameters
    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_DATE_2": fid_input_date_2,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process the API response
    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return invest_opinion(
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_input_date_1,
                fid_input_date_2,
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
# [Domestic Stocks] Market Analysis > Today's program trading activity by investor type [domestic-stock-116]
##############################################################################################

def investor_program_trade_today(
        mrkt_div_cls_code: str  # [Required] Market code (e.g. 1:KOSPI, 4:KOSDAQ)
) -> pd.DataFrame:
    """
    Retrieve intraday program trading by investor type.
    This endpoint provides the same data as the "Intraday Trends" table in KIS eFriend Plus screen [0466], Program Trading by Investor.
    
    Args:
        mrkt_div_cls_code (str): [Required] Market code (1: KOSPI, 4: KOSDAQ)
        
    Returns:
        pd.DataFrame: Program trading activity by investor type data
        
    Example:
        >>> df = investor_program_trade_today(mrkt_div_cls_code="1")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/investor-program-trade-today"

    if mrkt_div_cls_code == "":
        raise ValueError("mrkt_div_cls_code is required (e.g. '1' or '4')")

    tr_id = "HHPPG046600C1"

    params = {
        "MRKT_DIV_CLS_CODE": mrkt_div_cls_code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output1)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


########################################################################################
# [Domestic Stocks] Market Analysis  > Daily investor trading activity by stock[Daily investor trading activity by stock]
########################################################################################

def investor_trade_by_stock_daily(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_input_iscd: str,  # Input stock code
        fid_input_date_1: str,  # Input date 1
        fid_org_adj_prc: str,  # Adjusted or unadjusted prices
        fid_etc_cls_code: str,  # Other category code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Market Analysis 
    Daily investor trading activity by stock[Daily investor trading activity by stock]
    Return daily investor trading activity by stock as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): J:KRX, NX:NXT, UN:consolidated
        fid_input_iscd (str): Stock code (six digits)
        fid_input_date_1 (str): Input date(20250812)
        fid_org_adj_prc (str): Leave blank
        fid_etc_cls_code (str): Leave blank
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Daily investor trading activity by stock data
        
    Example:
        >>> df1, df2 = investor_trade_by_stock_daily(
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_input_iscd="005930",
        ...     fid_input_date_1="20250812",
        ...     fid_org_adj_prc="",
        ...     fid_etc_cls_code=""
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/investor-trade-by-stock-daily"
    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '005930')")
        raise ValueError("fid_input_iscd is required. (e.g. '005930')")
    if not fid_input_date_1:
        logger.error("fid_input_date_1 is required. (e.g. '20250812')")
        raise ValueError("fid_input_date_1 is required. (e.g. '20250812')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHPTJ04160001"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_ORG_ADJ_PRC": fid_org_adj_prc,
        "FID_ETC_CLS_CODE": fid_etc_cls_code,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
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

        # Process output2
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
            return investor_trade_by_stock_daily(
                fid_cond_mrkt_div_code,
                fid_input_iscd,
                fid_input_date_1,
                fid_org_adj_prc,
                fid_etc_cls_code,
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
# [Domestic Stocks] Market Analysis > Estimated trading activity of foreign investors and institutions by stock[v1_domestic-stock-046]
##############################################################################################

def investor_trend_estimate(
        mksc_shrn_iscd: str  # [Required] Stock symbol (e.g. 123456)
) -> pd.DataFrame:
    """
    Retrieve estimated foreign and institutional trading totals by domestic security.

    To view these data in the KIS mobile trading app, open Domestic Quotes > Investors > Investor Trends and select "Estimated (Shares)" on the left.

    These figures are cumulative totals of data entered by brokerage staff during the session.
    Typical update times are 09:30, 11:20, 13:20, and 14:30 for foreign investors and 10:00, 11:20, 13:20, and 14:30 for institutions. The schedule may change.
    
    Args:
        mksc_shrn_iscd (str): [Required] Stock symbol (e.g. 123456)

    Returns:
        pd.DataFrame: Estimated trading activity of foreign investors and institutions by stock data
        
    Example:
        >>> df = investor_trend_estimate(mksc_shrn_iscd="005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/investor-trend-estimate"

    if mksc_shrn_iscd == "":
        raise ValueError("mksc_shrn_iscd is required (ex. '123456')")

    tr_id = "HHPTJ04160200"

    params = {
        "MKSC_SHRN_ISCD": mksc_shrn_iscd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output2)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > KSD bonus issue calendar[domestic-stock-144]
##############################################################################################

def ksdinfo_bonus_issue(
        cts: str,  # CTS
        f_dt: str,  # Query start date
        t_dt: str,  # Query end date
        sht_cd: str,  # Stock code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD bonus issue calendar[domestic-stock-144]
    Return KSD bonus issue calendar as a DataFrame.
    
    Args:
        cts (str): blank
        f_dt (str): start date
        t_dt (str): end date
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD bonus issue calendar data
        
    Example:
        >>> df = ksdinfo_bonus_issue(" ", "20230101", "20231231", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/bonus-issue"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669101C0"

    params = {
        "CTS": cts,
        "F_DT": f_dt,
        "T_DT": t_dt,
        "SHT_CD": sht_cd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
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
            return ksdinfo_bonus_issue(
                cts,
                f_dt,
                t_dt,
                sht_cd,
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
# [Domestic Stocks] Stock Information > KSD capital reduction calendar [domestic-stock-149]
##############################################################################################

def ksdinfo_cap_dcrs(
        cts: str,  # CTS
        f_dt: str,  # Query start date
        t_dt: str,  # Query end date
        sht_cd: str,  # Stock code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD capital reduction calendar[domestic-stock-149]
    Return KSD capital reduction calendar as a DataFrame.
    
    Args:
        cts (str): blank
        f_dt (str): start date
        t_dt (str): end date
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD capital reduction calendar data
        
    Example:
        >>> df = ksdinfo_cap_dcrs(" ", "20230101", "20231231", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/cap-dcrs"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669106C0"

    params = {
        "CTS": cts,
        "F_DT": f_dt,
        "T_DT": t_dt,
        "SHT_CD": sht_cd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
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
            return ksdinfo_cap_dcrs(
                cts,
                f_dt,
                t_dt,
                sht_cd,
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
# [Domestic Stocks] Stock Information > KSD dividend calendar[domestic-stock-145]
##############################################################################################

def ksdinfo_dividend(
        cts: str,  # CTS
        gb1: str,  # Query type
        f_dt: str,  # Query start date
        t_dt: str,  # Query end date
        sht_cd: str,  # Stock code
        high_gb: str,  # High dividend flag
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD dividend calendar[domestic-stock-145]
    Return KSD dividend calendar as a DataFrame.
    
    Args:
        cts (str): blank
        gb1 (str): Dividend type (0: all dividends, 1: year-end dividend, 2: interim dividend)
        f_dt (str): start date
        t_dt (str): end date
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        high_gb (str): blank
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD dividend calendar data
        
    Example:
        >>> df = ksdinfo_dividend(" ", "0", "20230101", "20231231", " ", " ")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/dividend"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not gb1:
        logger.error("gb1 is required. (e.g. '0')")
        raise ValueError("gb1 is required. (e.g. '0')")

    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669102C0"

    params = {
        "CTS": cts,
        "GB1": gb1,
        "F_DT": f_dt,
        "T_DT": t_dt,
        "SHT_CD": sht_cd,
        "HIGH_GB": high_gb,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return ksdinfo_dividend(
                cts,
                gb1,
                f_dt,
                t_dt,
                sht_cd,
                high_gb,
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
# [Domestic Stocks] Stock Information > KSD unsubscribed share calendar[domestic-stock-152]
##############################################################################################

def ksdinfo_forfeit(
        sht_cd: str,  # Stock code
        t_dt: str,  # Query end date
        f_dt: str,  # Query start date
        cts: str,  # CTS
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD unsubscribed share calendar[domestic-stock-152]
    Return KSD unsubscribed share calendar as a DataFrame.
    
    Args:
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        t_dt (str): end date
        f_dt (str): start date
        cts (str): blank
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD unsubscribed share calendar data
        
    Example:
        >>> df = ksdinfo_forfeit("001440", "20240315", "20240314", " ")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/forfeit"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not t_dt:
        logger.error("t_dt is required. (e.g. '20240315')")
        raise ValueError("t_dt is required. (e.g. '20240315')")

    if not f_dt:
        logger.error("f_dt is required. (e.g. '20240314')")
        raise ValueError("f_dt is required. (e.g. '20240314')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669109C0"

    params = {
        "SHT_CD": sht_cd,
        "T_DT": t_dt,
        "F_DT": f_dt,
        "CTS": cts,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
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
            return ksdinfo_forfeit(
                sht_cd,
                t_dt,
                f_dt,
                cts,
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
# [Domestic Stocks] Stock Information > KSD listing calendar[domestic-stock-150]
##############################################################################################

def ksdinfo_list_info(
        sht_cd: str,  # Stock code
        t_dt: str,  # Query end date
        f_dt: str,  # Query start date
        cts: str,  # CTS
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD listing calendar[domestic-stock-150]
    Return KSD listing calendar as a DataFrame.
    
    Args:
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        t_dt (str): end date
        f_dt (str): start date
        cts (str): blank
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD listing calendar data
        
    Example:
        >>> df = ksdinfo_list_info("000660", "20231010", "20231001", "")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/list-info"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231010')")
        raise ValueError("t_dt is required. (e.g. '20231010')")
    if not f_dt:
        logger.error("f_dt is required. (e.g. '20231001')")
        raise ValueError("f_dt is required. (e.g. '20231001')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID

    tr_id = "HHKDB669107C0"

    # Set the request parameters
    params = {
        "SHT_CD": sht_cd,
        "T_DT": t_dt,
        "F_DT": f_dt,
        "CTS": cts,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process the API response
    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return ksdinfo_list_info(
                sht_cd,
                t_dt,
                f_dt,
                cts,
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
# [Domestic Stocks] Stock Information > KSD mandatory deposit calendar [domestic-stock-153]
##############################################################################################

def ksdinfo_mand_deposit(
        t_dt: str,  # Query end date
        sht_cd: str,  # Stock code
        f_dt: str,  # Query start date
        cts: str,  # CTS
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD mandatory deposit calendar[domestic-stock-153]
    Return KSD mandatory deposit calendar as a DataFrame.
    
    Args:
        t_dt (str): Query end date (e.g. '20230301')
        sht_cd (str): Security code. Leave blank to query all securities.
        f_dt (str): Query start date (e.g. '20230101')
        cts (str): CTS (blank)
        tr_cont (str): Pagination status flag (default: "")
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD mandatory deposit calendar data
        
    Example:
        >>> df = ksdinfo_mand_deposit('20230301', '005930', '20230101', '')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/mand-deposit"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not t_dt:
        logger.error("t_dt is required. (e.g. '20230301')")
        raise ValueError("t_dt is required. (e.g. '20230301')")

    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID

    tr_id = "HHKDB669110C0"

    # Set the request parameters
    params = {
        "T_DT": t_dt,
        "SHT_CD": sht_cd,
        "F_DT": f_dt,
        "CTS": cts,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process data after a successful API call
    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge with the existing DataFrame
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        # Fetch the next page
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return ksdinfo_mand_deposit(
                t_dt,
                sht_cd,
                f_dt,
                cts,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Log any API call failure
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > KSD merger and spin-off calendar[domestic-stock-147]
##############################################################################################

def ksdinfo_merger_split(
        cts: str,  # CTS
        f_dt: str,  # Query start date
        t_dt: str,  # Query end date
        sht_cd: str,  # Stock code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD merger and spin-off calendar[domestic-stock-147]
    Return KSD merger and spin-off calendar as a DataFrame.
    
    Args:
        cts (str): blank
        f_dt (str): start date
        t_dt (str): end date
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD merger and spin-off calendar data
        
    Example:
        >>> df = ksdinfo_merger_split(" ", "20230101", "20231231", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/merger-split"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669104C0"

    params = {
        "CTS": cts,
        "F_DT": f_dt,
        "T_DT": t_dt,
        "SHT_CD": sht_cd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output1'):
            current_data = pd.DataFrame(res.getBody().output1)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return ksdinfo_merger_split(
                cts,
                f_dt,
                t_dt,
                sht_cd,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Log any API call failure
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > KSD paid-in capital increase calendar[domestic-stock-143]
##############################################################################################

def ksdinfo_paidin_capin(
        cts: str,  # CTS
        gb1: str,  # Query type
        f_dt: str,  # Query start date
        t_dt: str,  # Query end date
        sht_cd: str,  # Stock code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD paid-in capital increase calendar[domestic-stock-143]
    Return KSD paid-in capital increase calendar as a DataFrame.
    
    Args:
        cts (str): blank
        gb1 (str): 1(by subscription date), 2(by reference date)
        f_dt (str): start date
        t_dt (str): end date
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD paid-in capital increase calendar data
        
    Example:
        >>> df = ksdinfo_paidin_capin(" ", "1", "20230101", "20231231", " ")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/paidin-capin"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not gb1:
        logger.error("gb1 is required. (e.g. '1')")
        raise ValueError("gb1 is required. (e.g. '1')")

    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669100C0"

    params = {
        "CTS": cts,
        "GB1": gb1,
        "F_DT": f_dt,
        "T_DT": t_dt,
        "SHT_CD": sht_cd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            current_data = pd.DataFrame(res.getBody().output1)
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
            return ksdinfo_paidin_capin(
                cts,
                gb1,
                f_dt,
                t_dt,
                sht_cd,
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
# [Domestic Stocks] Stock Information > KSD public offering subscription calendar[domestic-stock-151]
##############################################################################################

def ksdinfo_pub_offer(
        sht_cd: str,  # Stock code
        cts: str,  # CTS
        f_dt: str,  # Query start date
        t_dt: str,  # Query end date
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD public offering subscription calendar[domestic-stock-151]
    Return KSD public offering subscription calendar as a DataFrame.
    
    Args:
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        cts (str): blank
        f_dt (str): start date
        t_dt (str): end date
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD public offering subscription calendar data
        
    Example:
        >>> df = ksdinfo_pub_offer("000000", "", "20230101", "20231231")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/pub-offer"
    # Validate required parameters
    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669108C0"

    params = {
        "SHT_CD": sht_cd,
        "CTS": cts,
        "F_DT": f_dt,
        "T_DT": t_dt,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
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
            return ksdinfo_pub_offer(
                sht_cd,
                cts,
                f_dt,
                t_dt,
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
# [Domestic Stocks] Stock Information > KSD appraisal rights calendar[domestic-stock-146]
##############################################################################################

def ksdinfo_purreq(
        sht_cd: str,  # Stock code
        t_dt: str,  # Query end date
        f_dt: str,  # Query start date
        cts: str,  # CTS
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD appraisal rights calendar[domestic-stock-146]
    Return KSD appraisal rights calendar as a DataFrame.
    
    Args:
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        t_dt (str): end date
        f_dt (str): start date
        cts (str): blank
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD appraisal rights calendar data
        
    Example:
        >>> df = ksdinfo_purreq("005930", "20231010", "20231001", "")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/purreq"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231010')")
        raise ValueError("t_dt is required. (e.g. '20231010')")
    if not f_dt:
        logger.error("f_dt is required. (e.g. '20231001')")
        raise ValueError("f_dt is required. (e.g. '20231001')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669103C0"

    params = {
        "SHT_CD": sht_cd,
        "T_DT": t_dt,
        "F_DT": f_dt,
        "CTS": cts,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return ksdinfo_purreq(
                sht_cd,
                t_dt,
                f_dt,
                cts,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Handle API errors
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > KSD par value change calendar[domestic-stock-148]
##############################################################################################

def ksdinfo_rev_split(
        sht_cd: str,  # Stock code
        cts: str,  # CTS
        f_dt: str,  # Query start date
        t_dt: str,  # Query end date
        market_gb: str,  # Market
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD par value change calendar[domestic-stock-148]
    Return KSD par value change calendar as a DataFrame.
    
    Args:
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        cts (str): blank
        f_dt (str): start date
        t_dt (str): end date
        market_gb (str): 0:all, 1:KOSPI, 2:KOSDAQ
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD par value change calendar data
        
    Example:
        >>> df = ksdinfo_rev_split("001390", "", "20230101", "20231231", "0")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/rev-split"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    if market_gb not in ["0", "1", "2"]:
        logger.error("market_gb must be one of ['0', '1', '2'].")
        raise ValueError("market_gb must be one of ['0', '1', '2'].")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669105C0"

    params = {
        "SHT_CD": sht_cd,
        "CTS": cts,
        "F_DT": f_dt,
        "T_DT": t_dt,
        "MARKET_GB": market_gb,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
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
            return ksdinfo_rev_split(
                sht_cd,
                cts,
                f_dt,
                t_dt,
                market_gb,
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
# [Domestic Stocks] Stock Information > KSD shareholder meeting calendar[domestic-stock-154]
##############################################################################################

def ksdinfo_sharehld_meet(
        cts: str,  # CTS
        f_dt: str,  # Query start date
        t_dt: str,  # Query end date
        sht_cd: str,  # Stock code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    KSD shareholder meeting calendar[domestic-stock-154]
    Return KSD shareholder meeting calendar as a DataFrame.
    
    Args:
        cts (str): blank
        f_dt (str): start date
        t_dt (str): end date
        sht_cd (str): Leave blank for all securities, or enter the code for a single security
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: KSD shareholder meeting calendar data
        
    Example:
        >>> df = ksdinfo_sharehld_meet(" ", "20230101", "20231231", " ")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ksdinfo/sharehld-meet"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not f_dt:
        logger.error("f_dt is required. (e.g. '20230101')")
        raise ValueError("f_dt is required. (e.g. '20230101')")

    if not t_dt:
        logger.error("t_dt is required. (e.g. '20231231')")
        raise ValueError("t_dt is required. (e.g. '20231231')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "HHKDB669111C0"

    params = {
        "CTS": cts,
        "F_DT": f_dt,
        "T_DT": t_dt,
        "SHT_CD": sht_cd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output1'):
            current_data = pd.DataFrame(res.getBody().output1)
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
            return ksdinfo_sharehld_meet(
                cts,
                f_dt,
                t_dt,
                sht_cd,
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
# [Domestic Stocks] Stock Information > Stocks available to borrow from KIS [domestic-stock-195]
##############################################################################################

def lendable_by_company(
        excg_dvsn_cd: str,  # Exchange code
        pdno: str,  # Product code
        thco_stln_psbl_yn: str,  # Eligible to borrow from KIS
        inqr_dvsn_1: str,  # Query type 1
        ctx_area_fk200: str,  # Pagination search context (FK200)
        ctx_area_nk100: str,  # Pagination key (NK100)
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Stocks available to borrow from KIS[domestic-stock-195]
    Return stocks available to borrow from KIS as a DataFrame.
    
    Args:
        excg_dvsn_cd (str): Exchange (00: all, 02: KRX, 03: KOSDAQ)
        pdno (str): Leave blank for all securities, or enter a security code to filter the result
        thco_stln_psbl_yn (str): Y
        inqr_dvsn_1 (str): Query mode (0: all, 1: sort by security code)
        ctx_area_fk200 (str): Leave blank. Pagination is unavailable.
        ctx_area_nk100 (str): Leave blank. Pagination is unavailable.
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Stocks available to borrow from KIS data
        
    Example:
        >>> df1, df2 = lendable_by_company('00', '', 'Y', '0', '', '')
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/lendable-by-company"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not excg_dvsn_cd:
        logger.error("excg_dvsn_cd is required. (e.g. '00')")
        raise ValueError("excg_dvsn_cd is required. (e.g. '00')")

    if not thco_stln_psbl_yn:
        logger.error("thco_stln_psbl_yn is required. (e.g. 'Y')")
        raise ValueError("thco_stln_psbl_yn is required. (e.g. 'Y')")

    if not inqr_dvsn_1:
        logger.error("inqr_dvsn_1 is required. (e.g. '0')")
        raise ValueError("inqr_dvsn_1 is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "CTSC2702R"

    params = {
        "EXCG_DVSN_CD": excg_dvsn_cd,
        "PDNO": pdno,
        "THCO_STLN_PSBL_YN": thco_stln_psbl_yn,
        "INQR_DVSN_1": inqr_dvsn_1,
        "CTX_AREA_FK200": ctx_area_fk200,
        "CTX_AREA_NK100": ctx_area_nk100,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                # output1 can be a single object and output2 an array
                if isinstance(output_data, list):
                    current_data1 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating a DataFrame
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
        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                # output1 can be a single object and output2 an array
                if isinstance(output_data, list):
                    current_data2 = pd.DataFrame(output_data)
                else:
                    # Wrap a single object in a list before creating a DataFrame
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
            return lendable_by_company(
                excg_dvsn_cd,
                pdno,
                thco_stln_psbl_yn,
                inqr_dvsn_1,
                ctx_area_fk200,
                ctx_area_nk100,
                dataframe1, dataframe2, "N", depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stocks ranked by market capitalization [v1_domestic-stock-091]
##############################################################################################

def market_cap(
        fid_input_price_2: str,  # Input price 2
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_div_cls_code: str,  # Classification code
        fid_input_iscd: str,  # Input stock code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_input_price_1: str,  # Input price 1
        fid_vol_cnt: str,  # Trading volume
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None  # Accumulated DataFrame
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stocks ranked by market capitalization[v1_domestic-stock-091]
    Return domestic stocks ranked by market capitalization as a DataFrame.
    
    Args:
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        fid_cond_mrkt_div_code (str): Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): Unique key( 20174 )
        fid_div_cls_code (str): 0: all,  1:common stock,  2:preferred stock
        fid_input_iscd (str): 0000 for all securities, 0001 for KRX, 1001 for KOSDAQ, and 2001 for KOSPI 200
        fid_trgt_cls_code (str): 0 : all
        fid_trgt_exls_cls_code (str): 0 : all
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        
    Returns:
        Optional[pd.DataFrame]: Domestic stocks ranked by market capitalization data
        
    Example:
        >>> df = market_cap(
        ...     fid_input_price_2="",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20174",
        ...     fid_div_cls_code="0",
        ...     fid_input_iscd="0000",
        ...     fid_trgt_cls_code="0",
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_vol_cnt=""
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/market-cap"
    # Validate required parameters
    if fid_cond_mrkt_div_code != "J":
        raise ValueError("조건 시장 분류 코드 확인요망!!!")
    if fid_cond_scr_div_code != "20174":
        raise ValueError("조건 화면 분류 코드 확인요망!!!")
    if fid_div_cls_code not in ["0", "1", "2"]:
        raise ValueError("분류 구분 코드 확인요망!!!")
    if fid_input_iscd not in ["0000", "0001", "1001", "2001"]:
        raise ValueError("입력 종목코드 확인요망!!!")
    if fid_trgt_cls_code != "0":
        raise ValueError("대상 구분 코드 확인요망!!!")
    if fid_trgt_exls_cls_code != "0":
        raise ValueError("대상 제외 구분 코드 확인요망!!!")

    tr_id = "FHPST01740000"

    params = {
        "fid_input_price_2": fid_input_price_2,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_vol_cnt": fid_vol_cnt,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        current_data = pd.DataFrame(res.getBody().output) if hasattr(res.getBody(), 'output') else pd.DataFrame()

        # Merge with the existing DataFrame
        dataframe = pd.concat([dataframe, current_data], ignore_index=True) if dataframe is not None else current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont
        if tr_cont == "M":
            print("Call Next")
            ka.smart_sleep()
            return market_cap(
                fid_input_price_2,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_div_cls_code,
                fid_input_iscd,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
                fid_input_price_1,
                fid_vol_cnt,
                "N", dataframe
            )
        else:
            print("The End")
            return dataframe
    else:
        # Log the error
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Sectors and Other > Domestic futures trading dates [domestic-stock-160]
##############################################################################################

def market_time() -> pd.DataFrame:
    """
    Look up business days for domestic futures.
    The API takes no request body or query parameters.
    
    Returns:
        pd.DataFrame: Domestic futures trading dates data
        
    Example:
        >>> df = market_time()
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/market-time"

    tr_id = "HHMCM000002C0"  # Domestic futures trading dates

    params = {}

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        result = pd.DataFrame([res.getBody().output1])
        return result
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stock market valuation rankings[v1_domestic-stock-096]
##############################################################################################

def market_value(
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        fid_vol_cnt: str,  # Trading volume
        fid_input_option_1: str,  # Input option 1
        fid_input_option_2: str,  # Input option 2
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_blng_cls_code: str,  # Affiliation code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None  # Accumulated DataFrame
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stock market valuation rankings[v1_domestic-stock-096]
    Return domestic stock market valuation rankings as a DataFrame.
    
    Args:
        fid_trgt_cls_code (str): 0 : all
        fid_cond_mrkt_div_code (str): Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): Unique key( 20179 )
        fid_input_iscd (str): 0000 for all securities, 0001 for KRX, 1001 for KOSDAQ, and 2001 for KOSPI 200
        fid_div_cls_code (str): 0: all, 1: issues under supervision, 2: investment caution, 3: investment warning, 4: preliminary investment risk, 5: investment risk, 6: common shares, 7: preferred shares
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        fid_input_option_1 (str): Enter the fiscal year (ex 2023)
        fid_input_option_2 (str): Reporting period (0: first quarter, 1: first half, 2: third quarter, 3: fiscal year)
        fid_rank_sort_cls_code (str): Valuation metric (23: P/E, 24: P/B, 25: P/CF, 26: P/S, 27: EPS, 28: EVA, 29: EBITDA, 30: EV/EBITDA, 31: EBITDA/financing ratio)
        fid_blng_cls_code (str): 0 : all
        fid_trgt_exls_cls_code (str): 0 : all
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock market valuation rankings data
        
    Example:
        >>> df = market_value(
        ...     fid_trgt_cls_code="0",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20179",
        ...     fid_input_iscd="0000",
        ...     fid_div_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_input_price_2="",
        ...     fid_vol_cnt="",
        ...     fid_input_option_1="2023",
        ...     fid_input_option_2="3",
        ...     fid_rank_sort_cls_code="23",
        ...     fid_blng_cls_code="0",
        ...     fid_trgt_exls_cls_code="0"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/market-value"
    # Validate required parameters
    if fid_trgt_cls_code not in ["0"]:
        raise ValueError("대상 구분 코드 확인요망!!!")
    if fid_cond_mrkt_div_code not in ["J"]:
        raise ValueError("조건 시장 분류 코드 확인요망!!!")
    if fid_cond_scr_div_code != "20179":
        raise ValueError("조건 화면 분류 코드 확인요망!!!")
    if fid_input_iscd not in ["0000", "0001", "1001", "2001"]:
        raise ValueError("입력 종목코드 확인요망!!!")
    if fid_div_cls_code not in ["0", "1", "2", "3", "4", "5", "6", "7"]:
        raise ValueError("분류 구분 코드 확인요망!!!")
    if fid_input_option_2 not in ["0", "1", "2", "3"]:
        raise ValueError("입력 옵션2 확인요망!!!")
    if fid_rank_sort_cls_code not in ["23", "24", "25", "26", "27", "28", "29", "30", "31"]:
        raise ValueError("순위 정렬 구분 코드 확인요망!!!")
    if fid_blng_cls_code not in ["0"]:
        raise ValueError("소속 구분 코드 확인요망!!!")
    if fid_trgt_exls_cls_code not in ["0"]:
        raise ValueError("대상 제외 구분 코드 확인요망!!!")

    tr_id = "FHPST01790000"

    params = {
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_input_price_2": fid_input_price_2,
        "fid_vol_cnt": fid_vol_cnt,
        "fid_input_option_1": fid_input_option_1,
        "fid_input_option_2": fid_input_option_2,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_blng_cls_code": fid_blng_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            print("Call Next")
            ka.smart_sleep()
            return market_value(
                fid_trgt_cls_code,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_div_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                fid_vol_cnt,
                fid_input_option_1,
                fid_input_option_2,
                fid_rank_sort_cls_code,
                fid_blng_cls_code,
                fid_trgt_exls_cls_code,
                "N", dataframe
            )
        else:
            print("The End")
            return dataframe
    else:
        # Handle errors
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Domestic stock market funding overview [domestic-stock-193]
##############################################################################################

def mktfunds(
        fid_input_date_1: str = ""
) -> pd.DataFrame:
    """
    Retrieve a summary of domestic stock market funds. 
    This endpoint mirrors the KIS eFriend Plus screen [0470], "Stock Market Funds Summary". Values are in units of KRW 100 million.

    The Korea Financial Investment Association supplies these data, which may contain errors or be delayed.
    Use these data for reference. Users are responsible for their investment decisions. KIS and the Korea Financial Investment Association assume no legal liability for those decisions.
    
    Args:
        fid_input_date_1 (str): [Input date]
        
    Returns:
        pd.DataFrame: Domestic stock market funding overview data
        
    Example:
        >>> df = mktfunds()
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/mktfunds"

    tr_id = "FHKST649100C0"

    params = {
        "FID_INPUT_DATE_1": fid_input_date_1
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stocks closest to new highs or lows[v1_domestic-stock-105]
##############################################################################################

def near_new_highlow(
        fid_aply_rang_vol: str,  # Volume range limit
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_div_cls_code: str,  # Classification code
        fid_input_cnt_1: str,  # Input count 1
        fid_input_cnt_2: str,  # Input count 2
        fid_prc_cls_code: str,  # Price category code
        fid_input_iscd: str,  # Input stock code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_aply_rang_prc_1: str,  # Price range limit 1
        fid_aply_rang_prc_2: str,  # Price range limit 2
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None  # Accumulated DataFrame
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stocks closest to new highs or lows[v1_domestic-stock-105]
    Return domestic stocks closest to new highs or lows as a DataFrame.
    
    Args:
        fid_aply_rang_vol (str): 0: all, 100: 100 shares or more
        fid_cond_mrkt_div_code (str): Market code (stock J)
        fid_cond_scr_div_code (str): Unique key(20187)
        fid_div_cls_code (str): 0: all, 1: issues under supervision, 2: investment caution, 3: investment warning
        fid_input_cnt_1 (str): Minimum price divergence
        fid_input_cnt_2 (str): Maximum price divergence
        fid_prc_cls_code (str): 0:near a new high, 1:near a new low
        fid_input_iscd (str): 0000: all, 0001: KRX, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX 100
        fid_trgt_cls_code (str): 0: all
        fid_trgt_exls_cls_code (str): 0: all, 1: issues under supervision, 2: investment caution, 3: investment warning, 4: preliminary investment risk, 5: investment risk, 6: common shares, 7: preferred shares
        fid_aply_rang_prc_1 (str): minimum price
        fid_aply_rang_prc_2 (str): maximum price
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        
    Returns:
        Optional[pd.DataFrame]: Domestic stocks closest to new highs or lows data
        
    Example:
        >>> df = near_new_highlow(
        ...     fid_aply_rang_vol="0",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20187",
        ...     fid_div_cls_code="0",
        ...     fid_input_cnt_1="0",
        ...     fid_input_cnt_2="100",
        ...     fid_prc_cls_code="0",
        ...     fid_input_iscd="0000",
        ...     fid_trgt_cls_code="0",
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_aply_rang_prc_1="0",
        ...     fid_aply_rang_prc_2="1000000"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/near-new-highlow"
    # Validate required parameters
    if fid_aply_rang_vol not in ["0", "100"]:
        raise ValueError("적용 범위 거래량 확인요망!!!")
    if fid_cond_mrkt_div_code != "J":
        raise ValueError("조건 시장 분류 코드 확인요망!!!")
    if fid_cond_scr_div_code != "20187":
        raise ValueError("조건 화면 분류 코드 확인요망!!!")
    if fid_div_cls_code not in ["0", "1", "2", "3"]:
        raise ValueError("분류 구분 코드 확인요망!!!")
    if fid_prc_cls_code not in ["0", "1"]:
        raise ValueError("가격 구분 코드 확인요망!!!")
    if fid_input_iscd not in ["0000", "0001", "1001", "2001", "4001"]:
        raise ValueError("입력 종목코드 확인요망!!!")
    if fid_trgt_cls_code != "0":
        raise ValueError("대상 구분 코드 확인요망!!!")
    if fid_trgt_exls_cls_code not in ["0", "1", "2", "3", "4", "5", "6", "7"]:
        raise ValueError("대상 제외 구분 코드 확인요망!!!")

    tr_id = "FHPST01870000"

    params = {
        "fid_aply_rang_vol": fid_aply_rang_vol,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_cnt_1": fid_input_cnt_1,
        "fid_input_cnt_2": fid_input_cnt_2,
        "fid_prc_cls_code": fid_prc_cls_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_aply_rang_prc_1": fid_aply_rang_prc_1,
        "fid_aply_rang_prc_2": fid_aply_rang_prc_2,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge with the existing DataFrame
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            print("Call Next")
            ka.smart_sleep()
            return near_new_highlow(
                fid_aply_rang_vol,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_div_cls_code,
                fid_input_cnt_1,
                fid_input_cnt_2,
                fid_prc_cls_code,
                fid_input_iscd,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
                fid_aply_rang_prc_1,
                fid_aply_rang_prc_2,
                "N", dataframe
            )
        else:
            print("The End")
            return dataframe
    else:
        # Handle errors
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > Market news and disclosure headlines [domestic-stock-141]
##############################################################################################

def news_title(
        fid_news_ofer_entp_code: str,  # News provider code
        fid_cond_mrkt_cls_code: str,  # Market filter code
        fid_input_iscd: str,  # Input stock code
        fid_titl_cntt: str,  # Headline text
        fid_input_date_1: str,  # Input date
        fid_input_hour_1: str,  # Input time
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_input_srno: str,  # Input sequence number
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Sectors and Other 
    Market news and disclosure headlines[domestic-stock-141]
    Return market news and disclosure headlines as a DataFrame.
    
    Args:
        fid_news_ofer_entp_code (str): News provider code
        fid_cond_mrkt_cls_code (str): Market filter code
        fid_input_iscd (str): Input stock code
        fid_titl_cntt (str): Headline text
        fid_input_date_1 (str): Input date
        fid_input_hour_1 (str): Input time
        fid_rank_sort_cls_code (str): Ranking sort code
        fid_input_srno (str): Input sequence number
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Market news and disclosure headlines data
        
    Example:
        >>> df = news_title(
        ...     fid_news_ofer_entp_code='2',
        ...     fid_cond_mrkt_cls_code='00',
        ...     fid_input_iscd='005930',
        ...     fid_titl_cntt='',
        ...     fid_input_date_1='20231010',
        ...     fid_input_hour_1='090000',
        ...     fid_rank_sort_cls_code='01',
        ...     fid_input_srno='1'
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/news-title"
    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID
    tr_id = "FHKST01011800"

    # Set the request parameters
    params = {
        "FID_NEWS_OFER_ENTP_CODE": fid_news_ofer_entp_code,
        "FID_COND_MRKT_CLS_CODE": fid_cond_mrkt_cls_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_TITL_CNTT": fid_titl_cntt,
        "FID_INPUT_DATE_1": fid_input_date_1,
        "FID_INPUT_HOUR_1": fid_input_hour_1,
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,
        "FID_INPUT_SRNO": fid_input_srno,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process the API response
    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont
        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return news_title(
                fid_news_ofer_entp_code,
                fid_cond_mrkt_cls_code,
                fid_input_iscd,
                fid_titl_cntt,
                fid_input_date_1,
                fid_input_hour_1,
                fid_rank_sort_cls_code,
                fid_input_srno,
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
# [Domestic Stocks] Orders and Accounts > Stock cash orders[v1_domestic-stock-001]
##############################################################################################

def order_cash(
        env_dv: str,  # Trading environment (real: live, demo: paper)
        ord_dv: str,  # Buy/sell side (buy:buy, sell:sell)
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        pdno: str,  # Product code (Stock code)
        ord_dvsn: str,  # Order type
        ord_qty: str,  # Order quantity
        ord_unpr: str,  # Order unit price
        excg_id_dvsn_cd: str,  # Exchange ID code
        sll_type: str = "",  # Sell order type (for sell orders)
        cndt_pric: str = ""  # Trigger price
) -> pd.DataFrame:
    """
    Submit a domestic stock cash order.

    Use TTC0802U (cash buy) to buy on unsettled funds if the account is set up with a 40% margin requirement. 
    Use the separate margin order endpoint for margin purchases.

    Pass ORD_QTY (order quantity) and ORD_UNPR (unit price) as strings.

    When ORD_UNPR is omitted, the order amount is calculated using the upper price limit. Settlement uses the execution price.

    Use uppercase keys in POST request bodies.
    (EX. "CANO" : "12345678", "ACNT_PRDT_CD": "01",...)

    See the Korea Investment & Securities GitHub repository for Python code that processes the security master file.
    https://github.com/koreainvestment/open-trading-api/tree/main/stocks_info
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        ord_dv (str): [Required] Order side (buy: buy, sell: sell)
        cano (str): [Required] Account number (Account number)
        acnt_prdt_cd (str): [Required] Account product code (Product type code)
        pdno (str): [Required] Security code (6 characters, or 7 for ETNs)
        ord_dvsn (str): [Required] Order type
        ord_qty (str): [Required] Order quantity
        ord_unpr (str): [Required] Order unit price
        excg_id_dvsn_cd (str): [Required] Exchange ID code (KRX)
        sll_type (str): Sell type for sell orders (01: regular sale, 02: discretionary liquidation, 05: sale of borrowed shares)
        cndt_pric (str): Trigger price for stop-limit orders

    Returns:
        pd.DataFrame: stock order result data
        
    Example:
        >>> df = order_cash(env_dv="demo", ord_dv="buy", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, pdno="005930", ord_dvsn="00", ord_qty="1", ord_unpr="70000", excg_id_dvsn_cd="KRX")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/order-cash"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real:실전, demo:모의')")

    if ord_dv == "" or ord_dv is None:
        raise ValueError("ord_dv is required (e.g. 'buy:매수, sell:매도')")

    if cano == "" or cano is None:
        raise ValueError("cano is required (e.g. '종합계좌번호')")

    if acnt_prdt_cd == "" or acnt_prdt_cd is None:
        raise ValueError("acnt_prdt_cd is required (e.g. '상품유형코드')")

    if pdno == "" or pdno is None:
        raise ValueError("pdno is required (e.g. '종목코드(6자리) , ETN의 경우 7자리 입력')")

    if ord_dvsn == "" or ord_dvsn is None:
        raise ValueError("ord_dvsn is required (e.g. '')")

    if ord_qty == "" or ord_qty is None:
        raise ValueError("ord_qty is required (e.g. '')")

    if ord_unpr == "" or ord_unpr is None:
        raise ValueError("ord_unpr is required (e.g. '')")

    if excg_id_dvsn_cd == "" or excg_id_dvsn_cd is None:
        raise ValueError("excg_id_dvsn_cd is required (e.g. 'KRX')")

    # Set the transaction ID
    if env_dv == "real":
        if ord_dv == "sell":
            tr_id = "TTTC0011U"
        elif ord_dv == "buy":
            tr_id = "TTTC0012U"
        else:
            raise ValueError("ord_dv can only be sell or buy")
    elif env_dv == "demo":
        if ord_dv == "sell":
            tr_id = "VTTC0011U"
        elif ord_dv == "buy":
            tr_id = "VTTC0012U"
        else:
            raise ValueError("ord_dv can only be sell or buy")
    else:
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "PDNO": pdno,  # Product code
        "ORD_DVSN": ord_dvsn,  # Order type
        "ORD_QTY": ord_qty,  # Order quantity
        "ORD_UNPR": ord_unpr,  # Order unit price
        "EXCG_ID_DVSN_CD": excg_id_dvsn_cd,  # Exchange ID code
        "SLL_TYPE": sll_type,  # Sell order type
        "CNDT_PRIC": cndt_pric  # Trigger price
    }

    res = ka._url_fetch(api_url, tr_id, "", params, postFlag=True)

    if res.isOK():
        current_data = pd.DataFrame([res.getBody().output])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Stock margin orders[v1_domestic-stock-002]
##############################################################################################

def order_credit(
        ord_dv: str,  # Buy/sell side (buy:buy, sell:sell)
        cano: str,  # Account number (12345678)
        acnt_prdt_cd: str,  # Account product code (01)
        pdno: str,  # Product code (123456)
        crdt_type: str,  # Margin type
        loan_dt: str,  # Loan date
        ord_dvsn: str,  # Order type
        ord_qty: str,  # Order quantity
        ord_unpr: str,  # Order unit price
        excg_id_dvsn_cd: str = "",  # Exchange ID code (KRX:Korea Exchange, NXT:Nextrade, SOR:SOR)
        sll_type: str = "",  # Sell order type
        rsvn_ord_yn: str = "",  # Scheduled order flag (Y: scheduled order, N: margin order)
        emgc_ord_yn: str = "",  # Emergency order flag
        pgtr_dvsn: str = "",  # Program trade type
        mgco_aptm_odno: str = "",  # Order number assigned by the asset manager
        lqty_tr_ngtn_dtl_no: str = "",  # Block trade negotiation detail number
        lqty_tr_agmt_no: str = "",  # Block trade agreement number
        lqty_tr_ngtn_id: str = "",  # Block trade negotiator ID
        lp_ord_yn: str = "",  # Liquidity provider order flag
        mdia_odno: str = "",  # Channel order number
        ord_svr_dvsn_cd: str = "",  # Order server code
        pgm_nmpr_stmt_dvsn_cd: str = "",  # Program quote report code
        cvrg_slct_rson_cd: str = "",  # Forced liquidation reason code
        cvrg_seq: str = "",  # Forced liquidation sequence number
        cndt_pric: str = ""  # Trigger price
) -> pd.DataFrame:
    """
    Submit a domestic stock margin order. 
    This endpoint is available in live trading only.

    Use uppercase keys in POST request bodies.
    (EX. "CANO" : "12345678", "ACNT_PRDT_CD": "01",...)
    
    Args:
        ord_dv (str): [Required] Buy/sell side (e.g. buy:buy, sell:sell)
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01)
        pdno (str): [Required] Product number (e.g. 123456)
        crdt_type (str): [Required] Margin type. Sell: 22 new distribution stock loan, 24 new proprietary stock loan, 25 proprietary margin loan repayment, 27 distribution margin loan repayment. Buy: 21 new proprietary margin loan, 23 new distribution margin loan, 26 distribution stock loan repayment, 28 proprietary stock loan repayment.
        loan_dt (str): [Required] Loan date (yyyyMMdd). Use today's date for a margin buy and the security's original loan date for a margin sell.
        ord_dvsn (str): [Required] Order type 
        ord_qty (str): [Required] Order quantity
        ord_unpr (str): [Required] Order unit price
        excg_id_dvsn_cd (str): Exchange ID (KRX: Korea Exchange, NXT: Nextrade, SOR: smart order routing)
        sll_type (str): Sell order type
        rsvn_ord_yn (str): Whether to place a scheduled order (Y: scheduled order, N: margin order)
        emgc_ord_yn (str): Emergency order flag
        pgtr_dvsn (str): Program trade type
        mgco_aptm_odno (str): Order number assigned by the asset manager
        lqty_tr_ngtn_dtl_no (str): Block trade negotiation detail number
        lqty_tr_agmt_no (str): Block trade agreement number
        lqty_tr_ngtn_id (str): Block trade negotiator ID
        lp_ord_yn (str): Liquidity provider order flag
        mdia_odno (str): Channel order number
        ord_svr_dvsn_cd (str): Order server code
        pgm_nmpr_stmt_dvsn_cd (str): Program quote report code
        cvrg_slct_rson_cd (str): Forced liquidation reason code
        cvrg_seq (str): Forced liquidation sequence number
        cndt_pric (str): Trigger price

    Returns:
        pd.DataFrame: Stock margin orders result data
        
    Example:
        >>> df = order_credit(ord_dv="buy", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, pdno="005930", crdt_type="21", loan_dt="20220810", ord_dvsn="00", ord_qty="1", ord_unpr="55000")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/order-credit"

    # Validate required parameters
    if ord_dv == "" or ord_dv is None:
        raise ValueError("ord_dv is required (e.g. 'buy:매수, sell:매도')")

    if cano == "" or cano is None:
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "" or acnt_prdt_cd is None:
        raise ValueError("acnt_prdt_cd is required (e.g. '01')")

    if pdno == "" or pdno is None:
        raise ValueError("pdno is required (e.g. '123456')")

    if crdt_type == "" or crdt_type is None:
        raise ValueError(
            "crdt_type is required (e.g. '[매도] 22:유통대주신규, 24:자기대주신규, 25:자기융자상환, 27:유통융자상환 / [매수] 21:자기융자신규, 23:유통융자신규 , 26:유통대주상환, 28:자기대주상환')")

    if loan_dt == "" or loan_dt is None:
        raise ValueError("loan_dt is required (e.g. '[신용매수] 오늘날짜(yyyyMMdd), [신용매도] 매도할 종목의 대출일자(yyyyMMdd)')")

    if ord_dvsn == "" or ord_dvsn is None:
        raise ValueError("ord_dvsn is required")

    if ord_qty == "" or ord_qty is None:
        raise ValueError("ord_qty is required")

    if ord_unpr == "" or ord_unpr is None:
        raise ValueError("ord_unpr is required")

    # Set the transaction ID
    if ord_dv == "buy":
        tr_id = "TTTC0052U"
    elif ord_dv == "sell":
        tr_id = "TTTC0051U"
    else:
        raise ValueError("ord_dv can only be buy or sell")

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "PDNO": pdno,
        "CRDT_TYPE": crdt_type,
        "LOAN_DT": loan_dt,
        "ORD_DVSN": ord_dvsn,
        "ORD_QTY": ord_qty,
        "ORD_UNPR": ord_unpr
    }

    # Add optional parameters
    if excg_id_dvsn_cd:
        params["EXCG_ID_DVSN_CD"] = excg_id_dvsn_cd
    if sll_type:
        params["SLL_TYPE"] = sll_type
    if rsvn_ord_yn:
        params["RSVN_ORD_YN"] = rsvn_ord_yn
    if emgc_ord_yn:
        params["EMGC_ORD_YN"] = emgc_ord_yn
    if pgtr_dvsn:
        params["PGTR_DVSN"] = pgtr_dvsn
    if mgco_aptm_odno:
        params["MGCO_APTM_ODNO"] = mgco_aptm_odno
    if lqty_tr_ngtn_dtl_no:
        params["LQTY_TR_NGTN_DTL_NO"] = lqty_tr_ngtn_dtl_no
    if lqty_tr_agmt_no:
        params["LQTY_TR_AGMT_NO"] = lqty_tr_agmt_no
    if lqty_tr_ngtn_id:
        params["LQTY_TR_NGTN_ID"] = lqty_tr_ngtn_id
    if lp_ord_yn:
        params["LP_ORD_YN"] = lp_ord_yn
    if mdia_odno:
        params["MDIA_ODNO"] = mdia_odno
    if ord_svr_dvsn_cd:
        params["ORD_SVR_DVSN_CD"] = ord_svr_dvsn_cd
    if pgm_nmpr_stmt_dvsn_cd:
        params["PGM_NMPR_STMT_DVSN_CD"] = pgm_nmpr_stmt_dvsn_cd
    if cvrg_slct_rson_cd:
        params["CVRG_SLCT_RSON_CD"] = cvrg_slct_rson_cd
    if cvrg_seq:
        params["CVRG_SEQ"] = cvrg_seq
    if cndt_pric:
        params["CNDT_PRIC"] = cndt_pric

    res = ka._url_fetch(api_url, tr_id, "", params, postFlag=True)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output, index=[0])
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Scheduled stock orders[v1_domestic-stock-017]
##############################################################################################

def order_resv(
        cano: str,
        acnt_prdt_cd: str,
        pdno: str,
        ord_qty: str,
        ord_unpr: str,
        sll_buy_dvsn_cd: str,
        ord_dvsn_cd: str,
        ord_objt_cblc_dvsn_cd: str,
        loan_dt: Optional[str] = "",
        rsvn_ord_end_dt: Optional[str] = "",
        ldng_dt: Optional[str] = ""
) -> pd.DataFrame:
    """
    Submit a scheduled buy or sell order for a domestic stock.

    Use uppercase keys in POST request bodies.
    (EX. "CANO" : "12345678", "ACNT_PRDT_CD": "01",...)

    Notes
    1. Scheduled order entry is available from 15:40 until 07:30 on the next business day. 
        (Order entry is unavailable during server initialization from 23:40 to 00:10.)
        The broker sends no notification for scheduled order processing. Check the result before the market opens on the processing day.

    2. How scheduled orders work
    - Without an end date, the order is submitted once on the next business day.
    - With an end date, the broker resubmits the unfilled portion of the original quantity each business day through the end date.
        (The end date may be up to 30 calendar days from the next business day, including holidays.)
    - The broker processes one-time and date-range orders in the order they were received.
        Orders received during the date-range batch window (about 15:35 to 15:55) may be processed out of sequence on that day.
        
    - Scheduled order queries may be limited during the date-range batch window (about 15:35 to 15:55).
    - Each account can have up to 1,000 date-range scheduled orders.

    3. The broker may reject a scheduled order for the reasons below.
        Check the result before the market opens on the processing day.
        * Examples on the processing day include insufficient purchasing power or shares available to sell, invalid quantities or tick sizes, 
                                stock loan price restrictions, changes to margin or short-sale eligibility or price limits, market orders for securities with a newly established opening price, and missing trading service enrollment.

    4. Estimated next-day price limits use the current price at query time. They may change due to rights or bonus issues,
        dividends, capital reductions, mergers, or changes in par value. The broker may reject orders outside the resulting limits.
        Check the result before the market opens on the processing day.

    5. Price limits do not apply to securities in liquidation trading, ELWs, or warrants and transferable subscription rights.

    6. Canceling a date-range scheduled order after the market opens cancels future scheduled submissions only. 
        Orders already converted to regular orders remain active. Check the processing result before the market opens. 
    
    Args:
        cano (str): [Required] First 8 digits of the 8-2 digit account number
        acnt_prdt_cd (str): [Required] Last 2 digits of the 8-2 digit account number
        pdno (str): [Required] Stock symbol(six digits)
        ord_qty (str): [Required] Order quantity in shares
        ord_unpr (str): [Required] Unit price. Enter 0 for market or pre-market off-hours orders.
        sll_buy_dvsn_cd (str): [Required] Order side (01: sell, 02: buy)
        ord_dvsn_cd (str): [Required] Order type (00: limit, 01: market, 02: conditional limit, 05: pre-market off-hours)
        ord_objt_cblc_dvsn_cd (str): [Required] Order balance type (10: cash, 12-28: loan and repayment types)
        loan_dt (Optional[str]): Loan date
        rsvn_ord_end_dt (Optional[str]): Scheduled order end date (YYYYMMDD, at most 30 days from the next business day)
        ldng_dt (Optional[str]): stock lending date

    Returns:
        pd.DataFrame: scheduled order result data
        
    Example:
        >>> df = order_resv(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, pdno="005930", ord_qty="1", ord_unpr="55000", sll_buy_dvsn_cd="02", ord_dvsn_cd="00", ord_objt_cblc_dvsn_cd="10")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/order-resv"

    if cano == "" or cano is None:
        raise ValueError("cano is required (e.g. '계좌번호 체계(8-2)의 앞 8자리')")

    if acnt_prdt_cd == "" or acnt_prdt_cd is None:
        raise ValueError("acnt_prdt_cd is required (e.g. '계좌번호 체계(8-2)의 뒤 2자리')")

    if pdno == "" or pdno is None:
        raise ValueError("pdno is required (e.g. '종목코드(6자리)')")

    if ord_qty == "" or ord_qty is None:
        raise ValueError("ord_qty is required (e.g. '주0문주식수')")

    if ord_unpr == "" or ord_unpr is None:
        raise ValueError("ord_unpr is required (e.g. '1주당 가격, 시장가/장전 시간외는 0 입력')")

    if sll_buy_dvsn_cd == "" or sll_buy_dvsn_cd is None:
        raise ValueError("sll_buy_dvsn_cd is required (e.g. '01 : 매도, 02 : 매수')")

    if ord_dvsn_cd == "" or ord_dvsn_cd is None:
        raise ValueError("ord_dvsn_cd is required (e.g. '00 : 지정가, 01 : 시장가, 02 : 조건부지정가, 05 : 장전 시간외')")

    if ord_objt_cblc_dvsn_cd == "" or ord_objt_cblc_dvsn_cd is None:
        raise ValueError("ord_objt_cblc_dvsn_cd is required (e.g. '10: 현금, 12~28: 각종 대출/상환코드')")

    tr_id = "CTSC0008U"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "PDNO": pdno,
        "ORD_QTY": ord_qty,
        "ORD_UNPR": ord_unpr,
        "SLL_BUY_DVSN_CD": sll_buy_dvsn_cd,
        "ORD_DVSN_CD": ord_dvsn_cd,
        "ORD_OBJT_CBLC_DVSN_CD": ord_objt_cblc_dvsn_cd
    }

    if loan_dt:
        params["LOAN_DT"] = loan_dt
    if rsvn_ord_end_dt:
        params["RSVN_ORD_END_DT"] = rsvn_ord_end_dt
    if ldng_dt:
        params["LDNG_DT"] = ldng_dt

    res = ka._url_fetch(api_url, tr_id, "", params, postFlag=True)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output, index=[0])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Scheduled stock order inquiries[v1_domestic-stock-020]
##############################################################################################

def order_resv_ccnl(
        rsvn_ord_ord_dt: str,  # [Required] Scheduled order start date
        rsvn_ord_end_dt: str,  # [Required] Scheduled order end date
        tmnl_mdia_kind_cd: str,  # [Required] Terminal channel code (e.g. 00)
        cano: str,  # [Required] Account number
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 01)
        prcs_dvsn_cd: str,  # [Required] Processing type code (e.g. 0)
        cncl_yn: str,  # [Required] Cancellation flag (e.g. Y)
        rsvn_ord_seq: str = "",  # Scheduled order sequence number
        pdno: str = "",  # Product code (e.g. 005930)
        sll_buy_dvsn_cd: str = "",  # Buy/sell side code (e.g. 01)
        FK200: str = "",  # Pagination search context (FK200)
        NK200: str = "",  # Pagination key (NK200)
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Look up the processing history of scheduled domestic stock orders.
    Live and paper accounts can retrieve up to 20 records per request. Use pagination for additional records.
    
    Args:
        rsvn_ord_ord_dt (str): [Required] Scheduled order start date
        rsvn_ord_end_dt (str): [Required] Scheduled order end date 
        tmnl_mdia_kind_cd (str): [Required] Terminal channel code (e.g. 00)
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01)
        prcs_dvsn_cd (str): [Required] Processing type code (e.g. 0)
        cncl_yn (str): [Required] Cancellation flag (e.g. Y)
        rsvn_ord_seq (str): Scheduled order sequence number
        pdno (str): Product code (e.g. 005930)
        sll_buy_dvsn_cd (str): Buy/sell side code (e.g. 01)
        FK200 (str): Pagination search context (FK200)
        NK200 (str): Pagination key (NK200)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Scheduled stock order inquiries data
        
    Example:
        >>> df = order_resv_ccnl(
        ...     rsvn_ord_ord_dt="20220729",
        ...     rsvn_ord_end_dt="20220810", 
        ...     tmnl_mdia_kind_cd="00",
        ...     cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod,
        ...     prcs_dvsn_cd="0",
        ...     cncl_yn="Y"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/order-resv-ccnl"

    # Validate required parameters
    if rsvn_ord_ord_dt == "":
        raise ValueError("rsvn_ord_ord_dt is required")

    if rsvn_ord_end_dt == "":
        raise ValueError("rsvn_ord_end_dt is required")

    if tmnl_mdia_kind_cd == "":
        raise ValueError("tmnl_mdia_kind_cd is required (e.g. '00')")

    if cano == "":
        raise ValueError("cano is required")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '01')")

    if prcs_dvsn_cd == "":
        raise ValueError("prcs_dvsn_cd is required (e.g. '0')")

    if cncl_yn == "":
        raise ValueError("cncl_yn is required (e.g. 'Y')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "CTSC0004R"  # Scheduled stock order inquiries

    params = {
        "RSVN_ORD_ORD_DT": rsvn_ord_ord_dt,  # Scheduled order start date
        "RSVN_ORD_END_DT": rsvn_ord_end_dt,  # Scheduled order end date
        "TMNL_MDIA_KIND_CD": tmnl_mdia_kind_cd,  # Terminal channel code
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "PRCS_DVSN_CD": prcs_dvsn_cd,  # Processing type code
        "CNCL_YN": cncl_yn,  # Cancellation flag
        "RSVN_ORD_SEQ": rsvn_ord_seq,  # Scheduled order sequence number
        "PDNO": pdno,  # Product code
        "SLL_BUY_DVSN_CD": sll_buy_dvsn_cd,  # Buy/sell side code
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

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return order_resv_ccnl(
                rsvn_ord_ord_dt, rsvn_ord_end_dt, tmnl_mdia_kind_cd, cano, acnt_prdt_cd,
                prcs_dvsn_cd, cncl_yn, rsvn_ord_seq, pdno, sll_buy_dvsn_cd,
                FK200, NK200, "N", dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Amend or cancel scheduled stock orders[v1_domestic-stock-018,019]
##############################################################################################

def order_resv_rvsecncl(
        cano: str,  # [Required] Account number
        acnt_prdt_cd: str,  # [Required] Account product code
        rsvn_ord_seq: str,  # [Required] Scheduled order sequence number
        rsvn_ord_orgno: str,  # [Required] Scheduled order branch number
        rsvn_ord_ord_dt: str,  # [Required] Date the scheduled order was placed
        ord_type: str,  # [Required] Order type (e.g. cancel:cancel, modify:amend)
        pdno: Optional[str] = "",  # Stock code
        ord_qty: Optional[str] = "",  # Order quantity
        ord_unpr: Optional[str] = "",  # Order unit price
        sll_buy_dvsn_cd: Optional[str] = "",  # Buy/sell side code (e.g. 01:sell, 02:buy)
        ord_dvsn_cd: Optional[str] = "",  # Order type code (e.g. 00:limit order, 01:market order, 02:conditional limit order, 05:pre-market)
        ord_objt_cblc_dvsn_cd: Optional[str] = "",  # Order balance type code (e.g. 10 : cash, 12 : stock-backed loan, ... 28 : repayment of stock borrowed from KIS)
        loan_dt: Optional[str] = "",  # Loan date
        rsvn_ord_end_dt: Optional[str] = "",  # Scheduled order end date
        ctal_tlno: Optional[str] = ""  # Contact phone number
) -> pd.DataFrame:
    """
    Amend or cancel a scheduled domestic stock order.
    * Amendments require additional fields compared with cancellations. 
    See the parameters below.

    Use uppercase keys in POST request bodies.
    (EX. "CANO" : "12345678", "ACNT_PRDT_CD": "01",...)
    
    Args:
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code
        rsvn_ord_seq (str): [Required] Scheduled order sequence number
        rsvn_ord_orgno (str): [Required] Scheduled order branch number
        rsvn_ord_ord_dt (str): [Required] Date the scheduled order was placed
        ord_type (str): [Required] Order action (cancel: cancel, modify: amend)
        pdno (Optional[str]): Stock code
        ord_qty (Optional[str]): Order quantity
        ord_unpr (Optional[str]): Order unit price
        sll_buy_dvsn_cd (Optional[str]): Order side (01: sell, 02: buy)
        ord_dvsn_cd (Optional[str]): Order type (00: limit, 01: market, 02: conditional limit, 05: pre-market off-hours)
        ord_objt_cblc_dvsn_cd (Optional[str]): Order balance type (10: cash, 12: securities-backed loan, ... 28: proprietary stock loan repayment)
        loan_dt (Optional[str]): Loan date
        rsvn_ord_end_dt (Optional[str]): Scheduled order end date
        ctal_tlno (Optional[str]): Contact phone number

    Returns:
        pd.DataFrame: Amend or cancel scheduled stock orders result data
        
    Example:
        >>> df = order_resv_rvsecncl(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, rsvn_ord_seq="88793", rsvn_ord_orgno="123", rsvn_ord_ord_dt="20250113", ord_type="cancel")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/order-resv-rvsecncl"

    # Validate required parameters
    if cano == "" or cano is None:
        raise ValueError("cano is required")

    if acnt_prdt_cd == "" or acnt_prdt_cd is None:
        raise ValueError("acnt_prdt_cd is required")

    if rsvn_ord_seq == "" or rsvn_ord_seq is None:
        raise ValueError("rsvn_ord_seq is required")

    if rsvn_ord_orgno == "" or rsvn_ord_orgno is None:
        raise ValueError("rsvn_ord_orgno is required")

    if rsvn_ord_ord_dt == "" or rsvn_ord_ord_dt is None:
        raise ValueError("rsvn_ord_ord_dt is required")

    if ord_type == "" or ord_type is None:
        raise ValueError("ord_type is required")

    # Set the transaction ID
    if ord_type == "cancel":
        tr_id = "CTSC0009U"
    elif ord_type == "modify":
        tr_id = "CTSC0013U"
    else:
        raise ValueError("ord_type can only be cancel or modify")

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "RSVN_ORD_SEQ": rsvn_ord_seq,
        "RSVN_ORD_ORGNO": rsvn_ord_orgno,
        "RSVN_ORD_ORD_DT": rsvn_ord_ord_dt
    }

    # Add optional parameters
    if pdno:
        params["PDNO"] = pdno
    if ord_qty:
        params["ORD_QTY"] = ord_qty
    if ord_unpr:
        params["ORD_UNPR"] = ord_unpr
    if sll_buy_dvsn_cd:
        params["SLL_BUY_DVSN_CD"] = sll_buy_dvsn_cd
    if ord_dvsn_cd:
        params["ORD_DVSN_CD"] = ord_dvsn_cd
    if ord_objt_cblc_dvsn_cd:
        params["ORD_OBJT_CBLC_DVSN_CD"] = ord_objt_cblc_dvsn_cd
    if loan_dt:
        params["LOAN_DT"] = loan_dt
    if rsvn_ord_end_dt:
        params["RSVN_ORD_END_DT"] = rsvn_ord_end_dt
    if ctal_tlno:
        params["CTAL_TLNO"] = ctal_tlno

    res = ka._url_fetch(api_url, tr_id, "", params, postFlag=True)

    if res.isOK():
        current_data = pd.DataFrame([res.getBody().output])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Stock order amendments and cancellations[v1_domestic-stock-003]
##############################################################################################

def order_rvsecncl(
        env_dv: str,  # [Required] Trading environment (real: live, demo: paper)
        cano: str,  # [Required] Account number
        acnt_prdt_cd: str,  # [Required] Account product code
        krx_fwdg_ord_orgno: str,  # [Required] Order branch number sent to KRX
        orgn_odno: str,  # [Required] Original order number
        ord_dvsn: str,  # [Required] Order type
        rvse_cncl_dvsn_cd: str,  # [Required] Amend/cancel code (e.g. 01:amend,02:cancel)
        ord_qty: str,  # [Required] Order quantity
        ord_unpr: str,  # [Required] Order unit price
        qty_all_ord_yn: str,  # [Required] Apply to all remaining shares (e.g. Y:all shares, N:some shares)
        excg_id_dvsn_cd: str,  # [Required] Exchange ID code (e.g. KRX: Korea Exchange, NXT:alternative exchange,SOR:SOR)
        cndt_pric: Optional[str] = ""  # Trigger price
) -> pd.DataFrame:
    """
    Amend or cancel an order that has yet to fill.

    Amendments can change the original unit price or order type. The amended quantity cannot exceed the original quantity.

    Before submitting an amendment or cancellation, query the eligible orders endpoint and verify the eligible quantity in output.psbl_qty.

    Use uppercase keys in POST request bodies.
    (EX. "CANO" : "12345678", "ACNT_PRDT_CD": "01",...)
    
    Args:
        env_dv (str): [Required] Trading environment (real: live, demo: paper)
        cano (str): [Required] Account number
        acnt_prdt_cd (str): [Required] Account product code
        krx_fwdg_ord_orgno (str): [Required] Order branch number sent to KRX
        orgn_odno (str): [Required] Original order number
        ord_dvsn (str): [Required] Order type
        rvse_cncl_dvsn_cd (str): [Required] Amendment or cancellation code (01: amend, 02: cancel)
        ord_qty (str): [Required] Order quantity
        ord_unpr (str): [Required] Order unit price
        qty_all_ord_yn (str): [Required] Whether to use the full remaining quantity (Y: full, N: partial)
        excg_id_dvsn_cd (str): [Required] Exchange ID (KRX: Korea Exchange, NXT: alternative exchange, SOR: smart order routing)
        cndt_pric (Optional[str]): Trigger price

    Returns:
        pd.DataFrame: Stock order amendments and cancellations result data
        
    Example:
        >>> df = order_rvsecncl(env_dv="real", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, ...)
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/order-rvsecncl"

    # Validate required parameters
    if env_dv == "" or env_dv is None:
        raise ValueError("env_dv is required (e.g. 'real', 'demo')")

    if cano == "" or cano is None:
        raise ValueError("cano is required")

    if acnt_prdt_cd == "" or acnt_prdt_cd is None:
        raise ValueError("acnt_prdt_cd is required")

    if krx_fwdg_ord_orgno == "" or krx_fwdg_ord_orgno is None:
        raise ValueError("krx_fwdg_ord_orgno is required")

    if orgn_odno == "" or orgn_odno is None:
        raise ValueError("orgn_odno is required")

    if ord_dvsn == "" or ord_dvsn is None:
        raise ValueError("ord_dvsn is required")

    if rvse_cncl_dvsn_cd == "" or rvse_cncl_dvsn_cd is None:
        raise ValueError("rvse_cncl_dvsn_cd is required (e.g. '01', '02')")

    if ord_qty == "" or ord_qty is None:
        raise ValueError("ord_qty is required")

    if ord_unpr == "" or ord_unpr is None:
        raise ValueError("ord_unpr is required")

    if qty_all_ord_yn == "" or qty_all_ord_yn is None:
        raise ValueError("qty_all_ord_yn is required (e.g. 'Y', 'N')")

    if excg_id_dvsn_cd == "" or excg_id_dvsn_cd is None:
        raise ValueError("excg_id_dvsn_cd is required (e.g. 'KRX', 'NXT', 'SOR')")

    # Set the transaction ID
    if env_dv == "real":
        tr_id = "TTTC0013U"
    elif env_dv == "demo":
        tr_id = "VTTC0013U"
    else:
        raise ValueError("env_dv is required (e.g. 'real' or 'demo')")

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "KRX_FWDG_ORD_ORGNO": krx_fwdg_ord_orgno,
        "ORGN_ODNO": orgn_odno,
        "ORD_DVSN": ord_dvsn,
        "RVSE_CNCL_DVSN_CD": rvse_cncl_dvsn_cd,
        "ORD_QTY": ord_qty,
        "ORD_UNPR": ord_unpr,
        "QTY_ALL_ORD_YN": qty_all_ord_yn,
        "EXCG_ID_DVSN_CD": excg_id_dvsn_cd
    }

    # Add optional parameters
    if cndt_pric:
        params["CNDT_PRIC"] = cndt_pric

    res = ka._url_fetch(api_url, tr_id, "", params, postFlag=True)

    if res.isOK():
        return pd.DataFrame([res.getBody().output])
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Projected after-hours domestic stock price changes [domestic-stock-140]
##############################################################################################

def overtime_exp_trans_fluct(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:stock)
        fid_cond_scr_div_code: str,  # [Required] Screen filter code (e.g. 11186)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 0000:all, 0001:KOSPI, 1001:KOSDAQ)
        fid_rank_sort_cls_code: str,  # [Required] Ranking sort code (e.g. 0:percentage gain, 1:absolute gain, 2:unchanged, 3:percentage loss, 4:absolute loss)
        fid_div_cls_code: str,  # [Required] Classification code (e.g. 0:all, 1:stock under administrative supervision, 2:investment caution, 3:investment warning, 4:investment risk notice, 5:investment risk, 6:common stock, 7:preferred stock)
        fid_input_price_1: str = "",  # Input price 1
        fid_input_price_2: str = "",  # Input price 2
        fid_input_vol_1: str = ""  # Input volume
) -> pd.DataFrame:
    """
    Look up expected after-hours price changes for domestic stocks. 
    This endpoint mirrors the KIS eFriend Plus screen [0236], "Expected After-Hours Price Changes".
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J:stock)
        fid_cond_scr_div_code (str): [Required] Screen filter code (e.g. 11186)
        fid_input_iscd (str): [Required] Security code (0000: all, 0001: KOSPI, 1001: KOSDAQ)
        fid_rank_sort_cls_code (str): [Required] Rank sort code (0: percentage gain, 1: absolute gain, 2: flat, 3: percentage loss, 4: absolute loss)
        fid_div_cls_code (str): [Required] 0: all, 1: issues under supervision, 2: investment caution, 3: investment warning, 4: preliminary investment risk, 5: investment risk, 6: common shares, 7: preferred shares
        fid_input_price_1 (str): Input price 1
        fid_input_price_2 (str): Input price 2
        fid_input_vol_1 (str): Input volume

    Returns:
        pd.DataFrame: Projected after-hours domestic stock price changes data
        
    Example:
        >>> df = overtime_exp_trans_fluct("J", "11186", "0000", "0", "0")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/overtime-exp-trans-fluct"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '11186')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '0000')")

    if fid_rank_sort_cls_code == "":
        raise ValueError("fid_rank_sort_cls_code is required (e.g. '0')")

    if fid_div_cls_code == "":
        raise ValueError("fid_div_cls_code is required (e.g. '0')")

    tr_id = "FHKST11860000"  # Projected after-hours domestic stock price changes

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "FID_INPUT_PRICE_1": fid_input_price_1,
        "FID_INPUT_PRICE_2": fid_input_price_2,
        "FID_INPUT_VOL_1": fid_input_vol_1
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stock after-hours price change rankings[domestic-stock-138]
##############################################################################################

def overtime_fluctuation(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_mrkt_cls_code: str,  # Market code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        fid_vol_cnt: str,  # Trading volume
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stock after-hours price change rankings[domestic-stock-138]
    Return domestic stock after-hours price change rankings as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): Market code (J: stock)
        fid_mrkt_cls_code (str): Leave blank
        fid_cond_scr_div_code (str): Unique key(20234)
        fid_input_iscd (str): 0000: all, 0001: KOSPI, 1001: KOSDAQ
        fid_div_cls_code (str): 1: upper limit, 2: percentage gain, 3: flat, 4: lower limit, 5: percentage loss
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        fid_trgt_cls_code (str): Leave blank
        fid_trgt_exls_cls_code (str): Leave blank
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Domestic stock after-hours price change rankings data
        
    Example:
        >>> df1, df2 = overtime_fluctuation(
        ...     fid_cond_mrkt_div_code='J',
        ...     fid_mrkt_cls_code='',
        ...     fid_cond_scr_div_code='20234',
        ...     fid_input_iscd='0000',
        ...     fid_div_cls_code='1',
        ...     fid_input_price_1='',
        ...     fid_input_price_2='',
        ...     fid_vol_cnt='',
        ...     fid_trgt_cls_code='',
        ...     fid_trgt_exls_cls_code=''
        ... )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/overtime-fluctuation"
    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")
    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20234')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20234')")
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")
    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '1')")
        raise ValueError("fid_div_cls_code is required. (e.g. '1')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHPST02340000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_MRKT_CLS_CODE": fid_mrkt_cls_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "FID_INPUT_PRICE_1": fid_input_price_1,
        "FID_INPUT_PRICE_2": fid_input_price_2,
        "FID_VOL_CNT": fid_vol_cnt,
        "FID_TRGT_CLS_CODE": fid_trgt_cls_code,
        "FID_TRGT_EXLS_CLS_CODE": fid_trgt_exls_cls_code,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                current_data1 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe1 = pd.concat([dataframe1, current_data1],
                                       ignore_index=True) if dataframe1 is not None else current_data1
            else:
                dataframe1 = dataframe1 if dataframe1 is not None else pd.DataFrame()
        else:
            dataframe1 = dataframe1 if dataframe1 is not None else pd.DataFrame()

        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                current_data2 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe2 = pd.concat([dataframe2, current_data2],
                                       ignore_index=True) if dataframe2 is not None else current_data2
            else:
                dataframe2 = dataframe2 if dataframe2 is not None else pd.DataFrame()
        else:
            dataframe2 = dataframe2 if dataframe2 is not None else pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return overtime_fluctuation(
                fid_cond_mrkt_div_code,
                fid_mrkt_cls_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_div_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                fid_vol_cnt,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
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
# [Domestic Stocks] Domestic Stocks > Domestic stock after-hours volume rankings[domestic-stock-139]
##############################################################################################

def overtime_volume(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        fid_vol_cnt: str,  # Trading volume
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame for output2
        tr_cont: str = "",
        depth: int = 0,
        max_depth: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stock after-hours volume rankings[domestic-stock-139]
    Return domestic stock after-hours volume rankings as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): Market code (J: stock)
        fid_cond_scr_div_code (str): Unique key(20235)
        fid_input_iscd (str): 0000: all, 0001: KOSPI, 1001: KOSDAQ
        fid_rank_sort_cls_code (str): 0: open buy quantity, 1: open sell quantity, 2: trading volume
        fid_input_price_1 (str): minimum price
        fid_input_price_2 (str): maximum price
        fid_vol_cnt (str): minimum volume
        fid_trgt_cls_code (str): blank
        fid_trgt_exls_cls_code (str): blank
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame for output1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame for output2
        tr_cont (str): Pagination flag
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Domestic stock after-hours volume rankings data
        
    Example:
        >>> df1, df2 = overtime_volume(
                fid_cond_mrkt_div_code='J',
                fid_cond_scr_div_code='20235',
                fid_input_iscd='0000',
                fid_rank_sort_cls_code='2',
                fid_input_price_1='',
                fid_input_price_2='',
                fid_vol_cnt='',
                fid_trgt_cls_code='',
                fid_trgt_exls_cls_code=''
            )
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/overtime-volume"
    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")

    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20235')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20235')")

    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")

    if not fid_rank_sort_cls_code:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '2')")
        raise ValueError("fid_rank_sort_cls_code is required. (e.g. '2')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe1 if dataframe1 is not None else pd.DataFrame(), dataframe2 if dataframe2 is not None else pd.DataFrame()

    tr_id = "FHPST02350000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_RANK_SORT_CLS_CODE": fid_rank_sort_cls_code,
        "FID_INPUT_PRICE_1": fid_input_price_1,
        "FID_INPUT_PRICE_2": fid_input_price_2,
        "FID_VOL_CNT": fid_vol_cnt,
        "FID_TRGT_CLS_CODE": fid_trgt_cls_code,
        "FID_TRGT_EXLS_CLS_CODE": fid_trgt_exls_cls_code,
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1
        if hasattr(res.getBody(), 'output1'):
            output_data = res.getBody().output1
            if output_data:
                current_data1 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe1 = pd.concat([dataframe1, current_data1],
                                       ignore_index=True) if dataframe1 is not None else current_data1
            else:
                dataframe1 = dataframe1 if dataframe1 is not None else pd.DataFrame()
        else:
            dataframe1 = dataframe1 if dataframe1 is not None else pd.DataFrame()

        # Process output2
        if hasattr(res.getBody(), 'output2'):
            output_data = res.getBody().output2
            if output_data:
                current_data2 = pd.DataFrame(output_data if isinstance(output_data, list) else [output_data])
                dataframe2 = pd.concat([dataframe2, current_data2],
                                       ignore_index=True) if dataframe2 is not None else current_data2
            else:
                dataframe2 = dataframe2 if dataframe2 is not None else pd.DataFrame()
        else:
            dataframe2 = dataframe2 if dataframe2 is not None else pd.DataFrame()

        tr_cont = res.getHeader().tr_cont

        if tr_cont in ["M", "F"]:
            logger.info("Calling next page...")
            ka.smart_sleep()
            return overtime_volume(
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_rank_sort_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                fid_vol_cnt,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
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
# [Domestic Stocks] Market Analysis > Domestic stock volume by price level and trade proportions [domestic-stock-196]
##############################################################################################

def pbar_tratio(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 123456)
        fid_cond_scr_div_code: str,  # [Required] Screen filter code (e.g. 20113)
        fid_input_hour_1: str = "",  # Input time (default: "")
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Look up volume by price and trading shares for domestic stocks.
    This endpoint provides part of the data from KIS eFriend Plus screen [0113], "Intraday Volume by Price".
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market filter code (e.g. J)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)
        fid_cond_scr_div_code (str): [Required] Screen filter code (e.g. 20113)
        fid_input_hour_1 (str): Input time (default: "")

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Data from output1 and output2
        
    Example:
        >>> df1, df2 = pbar_tratio("J", "005930", "20113")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/pbar-tratio"

    # Validate required parameters
    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '20113')")

    tr_id = "FHPST01130000"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_HOUR_1": fid_input_hour_1
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 (object) - convert the object to a DataFrame
        output1_data = pd.DataFrame([res.getBody().output1])

        # output2 (array) - convert the array to a DataFrame
        output2_data = pd.DataFrame(res.getBody().output2)

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Retirement pension balance[v1_domestic-stock-036]
##############################################################################################

def pension_inquire_balance(
        cano: str,  # [Required] Account number (e.g. 12345678)
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 29)
        acca_dvsn_cd: str,  # [Required] Contribution category code (e.g. 00)
        inqr_dvsn: str,  # [Required] Query type (e.g. 00)
        FK100: str = "",  # Pagination search context (FK100)
        NK100: str = "",  # Pagination key (NK100)
        tr_cont: str = "",  # Pagination flag
        dataframe1: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 1
        dataframe2: Optional[pd.DataFrame] = None,  # Accumulated DataFrame 2
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    This endpoint covers stocks, ETFs, and ETNs. Funds are unavailable.

    Product code 55 (defined-contribution participant accounts) is unavailable on this endpoint.
    KIS Developers requires an account linked to an HTS ID to issue API credentials. Product code 55 does not qualify because it is not a directly held account.
    
    Args:
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 29)
        acca_dvsn_cd (str): [Required] Contribution category code (e.g. 00)
        inqr_dvsn (str): [Required] Query type (e.g. 00)
        FK100 (str): Pagination search context (FK100)
        NK100 (str): Pagination key (NK100)
        tr_cont (str): Pagination flag
        dataframe1 (Optional[pd.DataFrame]): Accumulated DataFrame 1
        dataframe2 (Optional[pd.DataFrame]): Accumulated DataFrame 2
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Retirement pension balances data
        
    Example:
        >>> df1, df2 = pension_inquire_balance(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, acca_dvsn_cd="00", inqr_dvsn="00")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/trading/pension/inquire-balance"

    if cano == "" or cano is None:
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "" or acnt_prdt_cd is None:
        raise ValueError("acnt_prdt_cd is required (e.g. '29')")

    if acca_dvsn_cd == "" or acca_dvsn_cd is None:
        raise ValueError("acca_dvsn_cd is required (e.g. '00')")

    if inqr_dvsn == "" or inqr_dvsn is None:
        raise ValueError("inqr_dvsn is required (e.g. '00')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe1 is None:
            dataframe1 = pd.DataFrame()
        if dataframe2 is None:
            dataframe2 = pd.DataFrame()
        return dataframe1, dataframe2

    tr_id = "TTTC2208R"  # Retirement pension balance

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "ACCA_DVSN_CD": acca_dvsn_cd,  # Contribution category code
        "INQR_DVSN": inqr_dvsn,  # Query type
        "CTX_AREA_FK100": FK100,  # Pagination search context (FK100)
        "CTX_AREA_NK100": NK100  # Pagination key (NK100)
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process output1 (array)
        current_data1 = pd.DataFrame(res.getBody().output1)
        if dataframe1 is not None:
            dataframe1 = pd.concat([dataframe1, current_data1], ignore_index=True)
        else:
            dataframe1 = current_data1

        # Process output2 (object)
        current_data2 = pd.DataFrame(res.getBody().output2, index=[0])
        if dataframe2 is not None:
            dataframe2 = pd.concat([dataframe2, current_data2], ignore_index=True)
        else:
            dataframe2 = current_data2

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return pension_inquire_balance(
                cano, acnt_prdt_cd, acca_dvsn_cd, inqr_dvsn, FK100, NK100, "N", dataframe1, dataframe2, depth + 1,
                max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe1, dataframe2
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Retirement pension unfilled orders[v1_domestic-stock-033]
##############################################################################################

def pension_inquire_daily_ccld(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        user_dvsn_cd: str,  # User category code
        sll_buy_dvsn_cd: str,  # Buy/sell side code
        ccld_nccs_dvsn: str,  # Fill status
        inqr_dvsn_3: str,  # Query type 3
        FK100: str = "",  # Pagination search context (FK100)
        NK100: str = "",  # Pagination key (NK100)
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    [Domestic Stocks] Orders and Accounts > Retirement pension unfilled orders[v1_domestic-stock-033]
    Product code 55 (defined-contribution participant accounts) is unavailable on this endpoint.
    KIS Developers requires an account linked to an HTS ID to issue API credentials. Product code 55 does not qualify because it is not a directly held account.
    
    Args:
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 29)
        user_dvsn_cd (str): [Required] User category code (e.g. %%)
        sll_buy_dvsn_cd (str): [Required] Order side (00: all, 01: sell, 02: buy)
        ccld_nccs_dvsn (str): [Required] Fill status (%%: all, 01: filled, 02: unfilled)
        inqr_dvsn_3 (str): [Required] Query type 3 (00: all)
        FK100 (str): Pagination search context (FK100)
        NK100 (str): Pagination key (NK100)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Retirement pension unfilled orders data
        
    Example:
        >>> df = pension_inquire_daily_ccld(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, user_dvsn_cd="%%", sll_buy_dvsn_cd="00", ccld_nccs_dvsn="%%", inqr_dvsn_3="00")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/pension/inquire-daily-ccld"

    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '29')")

    if user_dvsn_cd == "":
        raise ValueError("user_dvsn_cd is required (e.g. '%%')")

    if sll_buy_dvsn_cd == "":
        raise ValueError("sll_buy_dvsn_cd is required (e.g. '00: 전체, 01: 매도, 02: 매수')")

    if ccld_nccs_dvsn == "":
        raise ValueError("ccld_nccs_dvsn is required (e.g. '%%: 전체, 01: 체결, 02: 미체결')")

    if inqr_dvsn_3 == "":
        raise ValueError("inqr_dvsn_3 is required (e.g. '00: 전체')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "TTTC2201R"  # Retirement pension unfilled orders

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "USER_DVSN_CD": user_dvsn_cd,  # User category code
        "SLL_BUY_DVSN_CD": sll_buy_dvsn_cd,  # Buy/sell side code
        "CCLD_NCCS_DVSN": ccld_nccs_dvsn,  # Fill status
        "INQR_DVSN_3": inqr_dvsn_3,  # Query type 3
        "CTX_AREA_FK100": FK100,
        "CTX_AREA_NK100": NK100
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return pension_inquire_daily_ccld(
                cano, acnt_prdt_cd, user_dvsn_cd, sll_buy_dvsn_cd, ccld_nccs_dvsn, inqr_dvsn_3, FK100, NK100, "N",
                dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Retirement pension cash balance[v1_domestic-stock-035]
##############################################################################################

def pension_inquire_deposit(
        cano: str,  # Account number (12345678)
        acnt_prdt_cd: str,  # Account product code (29)
        acca_dvsn_cd: str  # Contribution category code (00)
) -> pd.DataFrame:
    """
    Product code 55 (defined-contribution participant accounts) is unavailable on this endpoint.
    KIS Developers requires an account linked to an HTS ID to issue API credentials. Product code 55 does not qualify because it is not a directly held account.
    
    Args:
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 29)
        acca_dvsn_cd (str): [Required] Contribution category code (e.g. 00)

    Returns:
        pd.DataFrame: Retirement pension cash balances data
        
    Example:
        >>> df = pension_inquire_deposit(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, acca_dvsn_cd="00")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/pension/inquire-deposit"

    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '29')")

    if acca_dvsn_cd == "":
        raise ValueError("acca_dvsn_cd is required (e.g. '00')")

    tr_id = "TTTC0506R"  # Retirement pension cash balance

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "ACCA_DVSN_CD": acca_dvsn_cd  # Contribution category code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame([res.getBody().output])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Retirement pension balance by execution[v1_domestic-stock-032]
##############################################################################################

def pension_inquire_present_balance(
        cano: str,  # Account number
        acnt_prdt_cd: str,  # Account product code
        user_dvsn_cd: str,  # Product code
        FK100: str = "",  # Pagination search context (FK100)
        NK100: str = ""  # Pagination key (NK100)
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    [Domestic Stocks] Orders and Accounts > Retirement pension balance by execution[v1_domestic-stock-032]
    
    Product code 55 (defined-contribution participant accounts) is unavailable on this endpoint.
    KIS Developers requires an account linked to an HTS ID to issue API credentials. Product code 55 does not qualify because it is not a directly held account.
    
    Args:
        cano (str): [Required] Account number (e.g. '12345678')
        acnt_prdt_cd (str): [Required] Account product code (e.g. '29')
        user_dvsn_cd (str): [Required] Product number (e.g. '00')
        FK100 (str): Pagination search context (FK100)
        NK100 (str): Pagination key (NK100)

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Tuple of DataFrames (output1, output2)
        
    Example:
        >>> df1, df2 = pension_inquire_present_balance(cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, user_dvsn_cd="00")
        >>> print(df1)
        >>> print(df2)
    """
    api_url = "/uapi/domestic-stock/v1/trading/pension/inquire-present-balance"

    # Validate required parameters
    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '29')")

    if user_dvsn_cd == "":
        raise ValueError("user_dvsn_cd is required (e.g. '00')")

    tr_id = "TTTC2202R"  # Retirement pension balance by execution

    params = {
        "CANO": cano,  # Account number
        "ACNT_PRDT_CD": acnt_prdt_cd,  # Account product code
        "USER_DVSN_CD": user_dvsn_cd,  # Product code
        "CTX_AREA_FK100": FK100,  # Pagination search context (FK100)
        "CTX_AREA_NK100": NK100  # Pagination key (NK100)
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        # output1 (array) - holdings
        output1_data = pd.DataFrame(res.getBody().output1)

        # output2 (array) - account summary
        output2_data = pd.DataFrame(res.getBody().output2)

        return output1_data, output2_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame(), pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Retirement pension buying power[v1_domestic-stock-034]
##############################################################################################

def pension_inquire_psbl_order(
        cano: str,  # [Required] Account number (e.g. 12345678)
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 29)
        pdno: str,  # [Required] Product number (e.g. 123456)
        acca_dvsn_cd: str,  # [Required] Contribution category code (e.g. 00)
        cma_evlu_amt_icld_yn: str,  # [Required] Include the CMA valuation (e.g. Y:include, N:exclude)
        ord_unpr: str,  # [Required] Order unit price
        ord_dvsn: str  # [Required] Order type (e.g. 00: limit order, 01: market order)
) -> pd.DataFrame:
    """
    [Domestic Stocks] Orders and Accounts > Retirement pension buying power[v1_domestic-stock-034]
    
    Product code 55 (defined-contribution participant accounts) is unavailable on this endpoint.
    KIS Developers requires an account linked to an HTS ID to issue API credentials. Product code 55 does not qualify because it is not a directly held account.
    
    Args:
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 29)
        pdno (str): [Required] Product number (e.g. 123456)
        acca_dvsn_cd (str): [Required] Contribution category code (e.g. 00)
        cma_evlu_amt_icld_yn (str): [Required] Include the CMA valuation (Y: include, N: exclude)
        ord_unpr (str): [Required] Order unit price
        ord_dvsn (str): [Required] Order type (00: limit, 01: market)

    Returns:
        pd.DataFrame: Retirement pension buying power data
        
    Example:
        >>> df = pension_inquire_psbl_order(
        ...     cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod,
        ...     pdno="069500",
        ...     acca_dvsn_cd="00",
        ...     cma_evlu_amt_icld_yn="Y",
        ...     ord_unpr="30800",
        ...     ord_dvsn="00"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/pension/inquire-psbl-order"

    # Validate required parameters
    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '29')")

    if pdno == "":
        raise ValueError("pdno is required (e.g. '123456')")

    if acca_dvsn_cd == "":
        raise ValueError("acca_dvsn_cd is required (e.g. '00')")

    if cma_evlu_amt_icld_yn == "":
        raise ValueError("cma_evlu_amt_icld_yn is required (e.g. 'Y:포함, N:미포함')")

    if ord_unpr == "":
        raise ValueError("ord_unpr is required")

    if ord_dvsn == "":
        raise ValueError("ord_dvsn is required (e.g. '00: 지정가, 01: 시장가')")

    tr_id = "TTTC0503R"

    params = {
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "PDNO": pdno,
        "ACCA_DVSN_CD": acca_dvsn_cd,
        "CMA_EVLU_AMT_ICLD_YN": cma_evlu_amt_icld_yn,
        "ORD_UNPR": ord_unpr,
        "ORD_DVSN": ord_dvsn
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output, index=[0])
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Orders and Accounts > Account corporate actions over a date range [domestic-stock-211]
##############################################################################################

def period_rights(
        inqr_dvsn: str,  # [Required] Query type (e.g. 03)
        cano: str,  # [Required] Account number (e.g. 12345678)
        acnt_prdt_cd: str,  # [Required] Account product code (e.g. 01 or 22)
        inqr_strt_dt: str,  # [Required] Query start date (e.g. 20250101)
        inqr_end_dt: str,  # [Required] Query end date (e.g. 20250103)
        cust_rncno25: str = "",  # Customer identity verification number25
        hmid: str = "",  # HomeNet ID
        rght_type_cd: str = "",  # Corporate action type code
        pdno: str = "",  # Product code
        prdt_type_cd: str = "",  # Product type code
        NK100: str = "",  # Pagination key (NK100)
        FK100: str = "",  # Pagination search context (FK100)
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Internal recursion depth (managed automatically)
        max_depth: int = 10  # Maximum recursion depth
) -> pd.DataFrame:
    """
    Query account corporate actions by date range.
    This endpoint mirrors the KIS eFriend Plus screen [7344], "Status by Corporate Action Type".
    
    Args:
        inqr_dvsn (str): [Required] Query type (e.g. 03)
        cano (str): [Required] Account number (e.g. 12345678)
        acnt_prdt_cd (str): [Required] Account product code (e.g. 01 or 22)
        inqr_strt_dt (str): [Required] Query start date (e.g. 20250101)
        inqr_end_dt (str): [Required] Query end date (e.g. 20250103)
        cust_rncno25 (str): Customer identity verification number25
        hmid (str): HomeNet ID
        rght_type_cd (str): Corporate action type code
        pdno (str): Product code
        prdt_type_cd (str): Product type code
        NK100 (str): Pagination key (NK100)
        FK100 (str): Pagination search context (FK100)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Internal recursion depth (managed automatically)
        max_depth (int): Maximum recursion depth

    Returns:
        pd.DataFrame: Account corporate actions over a date range data
        
    Example:
        >>> df = period_rights(inqr_dvsn="03", cano=trenv.my_acct, acnt_prdt_cd=trenv.my_prod, inqr_strt_dt="20250101", inqr_end_dt="20250103")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/trading/period-rights"

    if inqr_dvsn == "":
        raise ValueError("inqr_dvsn is required (e.g. '03')")

    if cano == "":
        raise ValueError("cano is required (e.g. '12345678')")

    if acnt_prdt_cd == "":
        raise ValueError("acnt_prdt_cd is required (e.g. '01' or '22')")

    if inqr_strt_dt == "":
        raise ValueError("inqr_strt_dt is required (e.g. '20250101')")

    if inqr_end_dt == "":
        raise ValueError("inqr_end_dt is required (e.g. '20250103')")

    if depth > max_depth:
        logging.warning("Max recursive depth reached.")
        if dataframe is None:
            return pd.DataFrame()
        else:
            return dataframe

    tr_id = "CTRGA011R"  # Account corporate actions over a date range

    params = {
        "INQR_DVSN": inqr_dvsn,
        "CANO": cano,
        "ACNT_PRDT_CD": acnt_prdt_cd,
        "INQR_STRT_DT": inqr_strt_dt,
        "INQR_END_DT": inqr_end_dt,
        "CUST_RNCNO25": cust_rncno25,
        "HMID": hmid,
        "RGHT_TYPE_CD": rght_type_cd,
        "PDNO": pdno,
        "PRDT_TYPE_CD": prdt_type_cd,
        "CTX_AREA_NK100": NK100,
        "CTX_AREA_FK100": FK100
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont
        FK100 = res.getBody().ctx_area_fk100
        NK100 = res.getBody().ctx_area_nk100

        if tr_cont in ["M", "F"]:  # Another page is available
            logging.info("Call Next page...")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return period_rights(
                inqr_dvsn, cano, acnt_prdt_cd, inqr_strt_dt, inqr_end_dt,
                cust_rncno25, hmid, rght_type_cd, pdno, prdt_type_cd,
                NK100, FK100, "N", dataframe, depth + 1, max_depth
            )
        else:
            logging.info("Data fetch complete.")
            return dataframe
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Preferred domestic stocks ranked by price divergence[v1_domestic-stock-094]
##############################################################################################

def prefer_disparate_ratio(
        fid_vol_cnt: str,  # Trading volume
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_div_cls_code: str,  # Classification code
        fid_input_iscd: str,  # Input stock code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Preferred domestic stocks ranked by price divergence[v1_domestic-stock-094]
    Return preferred domestic stocks ranked by price divergence as a DataFrame.
    
    Args:
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        fid_cond_mrkt_div_code (str): Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): Unique key( 20177 )
        fid_div_cls_code (str): 0: all
        fid_input_iscd (str): 0000 for all securities, 0001 for KRX, 1001 for KOSDAQ, and 2001 for KOSPI 200
        fid_trgt_cls_code (str): 0 : all
        fid_trgt_exls_cls_code (str): 0 : all
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Preferred domestic stocks ranked by price divergence data
        
    Example:
        >>> df = prefer_disparate_ratio(
        ...     fid_vol_cnt="",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20177",
        ...     fid_div_cls_code="0",
        ...     fid_input_iscd="0000",
        ...     fid_trgt_cls_code="0",
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_input_price_2=""
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/prefer-disparate-ratio"
    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")
    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20177')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20177')")
    if not fid_div_cls_code:
        logger.error("fid_div_cls_code is required. (e.g. '0')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0')")
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000')")
    if not fid_trgt_cls_code:
        logger.error("fid_trgt_cls_code is required. (e.g. '0')")
        raise ValueError("fid_trgt_cls_code is required. (e.g. '0')")
    if not fid_trgt_exls_cls_code:
        logger.error("fid_trgt_exls_cls_code is required. (e.g. '0')")
        raise ValueError("fid_trgt_exls_cls_code is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST01770000"

    params = {
        "fid_vol_cnt": fid_vol_cnt,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_input_price_2": fid_input_price_2,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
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
            return prefer_disparate_ratio(
                fid_vol_cnt,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_div_cls_code,
                fid_input_iscd,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Handle API errors
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stock earnings and asset metric rankings[v1_domestic-stock-090]
##############################################################################################

def profit_asset_index(
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        fid_vol_cnt: str,  # Trading volume
        fid_input_option_1: str,  # Input option 1
        fid_input_option_2: str,  # Input option 2
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_blng_cls_code: str,  # Affiliation code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None  # Accumulated DataFrame
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stock earnings and asset metric rankings[v1_domestic-stock-090]
    Return domestic stock earnings and asset metric rankings as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market code (J: KRX, NX: NXT)
        fid_trgt_cls_code (str): Inclusion filter code (required)
        fid_cond_scr_div_code (str): Screen filter code (required)
        fid_input_iscd (str): Input stock code (required)
        fid_div_cls_code (str): Classification code (required)
        fid_input_price_1 (str): Input price 1 (required)
        fid_input_price_2 (str): Input price 2 (required)
        fid_vol_cnt (str): Trading volume (required)
        fid_input_option_1 (str): Input option 1 (required)
        fid_input_option_2 (str): Input option 2 (required)
        fid_rank_sort_cls_code (str): Ranking sort code (required)
        fid_blng_cls_code (str): Affiliation code (required)
        fid_trgt_exls_cls_code (str): Exclusion filter code (required)
        tr_cont (str): Pagination flag (optional)
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame (optional)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock earnings and asset metric rankings data
        
    Example:
        >>> df = profit_asset_index(
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_trgt_cls_code="0",
        ...     fid_cond_scr_div_code="20173",
        ...     fid_input_iscd="0000",
        ...     fid_div_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_input_price_2="",
        ...     fid_vol_cnt="",
        ...     fid_input_option_1="2023",
        ...     fid_input_option_2="0",
        ...     fid_rank_sort_cls_code="0",
        ...     fid_blng_cls_code="0",
        ...     fid_trgt_exls_cls_code="0"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/profit-asset-index"
    # Validate required parameters
    if fid_cond_mrkt_div_code != "J":
        raise ValueError("조건 시장 분류 코드 확인요망!!!")
    if fid_trgt_cls_code != "0":
        raise ValueError("대상 구분 코드 확인요망!!!")
    if fid_cond_scr_div_code != "20173":
        raise ValueError("조건 화면 분류 코드 확인요망!!!")
    if fid_input_iscd not in ["0000", "0001", "1001", "2001"]:
        raise ValueError("입력 종목코드 확인요망!!!")
    if fid_div_cls_code != "0":
        raise ValueError("분류 구분 코드 확인요망!!!")
    if fid_input_option_1 != "2023":
        raise ValueError("입력 옵션1 확인요망!!!")
    if fid_input_option_2 not in ["0", "1", "2", "3"]:
        raise ValueError("입력 옵션2 확인요망!!!")
    if fid_rank_sort_cls_code not in ["0", "1", "2", "3", "4", "5", "6"]:
        raise ValueError("순위 정렬 구분 코드 확인요망!!!")
    if fid_blng_cls_code != "0":
        raise ValueError("소속 구분 코드 확인요망!!!")
    if fid_trgt_exls_cls_code != "0":
        raise ValueError("대상 제외 구분 코드 확인요망!!!")

    tr_id = "FHPST01730000"

    params = {
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_input_price_2": fid_input_price_2,
        "fid_vol_cnt": fid_vol_cnt,
        "fid_input_option_1": fid_input_option_1,
        "fid_input_option_2": fid_input_option_2,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_blng_cls_code": fid_blng_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            print("Call Next")
            ka.smart_sleep()
            return profit_asset_index(
                fid_cond_mrkt_div_code,
                fid_trgt_cls_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_div_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                fid_vol_cnt,
                fid_input_option_1,
                fid_input_option_2,
                fid_rank_sort_cls_code,
                fid_blng_cls_code,
                fid_trgt_exls_cls_code,
                "N", dataframe
            )
        else:
            print("The End")
            return dataframe
    else:
        # Handle errors
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Program trading trends by stock (executions)[v1_domestic-stock-044]
##############################################################################################

def program_trade_by_stock(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:KRX,NX:NXT,UN:consolidated)
        fid_input_iscd: str  # [Required] Stock symbol (e.g. 123456)
) -> pd.DataFrame:
    """
    Retrieve executed program trading activity by domestic security.

    See KIS eFriend Plus screen [0465], "Program Trading Trends by Security", or Domestic Quotes > Other Trading Flows > Program in the KIS mobile app.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market code (J: KRX, NX: NXT, UN: consolidated)
        fid_input_iscd (str): [Required] Stock symbol (e.g. 123456)

    Returns:
        pd.DataFrame: Program trading trends by stock data
        
    Example:
        >>> df = program_trade_by_stock(fid_cond_mrkt_div_code="J", fid_input_iscd="005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/program-trade-by-stock"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (ex. J:KRX,NX:NXT,UN:통합)")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (ex. 123456)")

    tr_id = "FHPPG04650101"  # Program trading trends by stock (executions)

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,  # Market filter code
        "FID_INPUT_ISCD": fid_input_iscd  # Stock code
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Daily program trading trends by stock [domestic-stock-113]
##############################################################################################

def program_trade_by_stock_daily(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J:KRX,NX:NXT,UN:consolidated)
        fid_input_iscd: str,  # [Required] Input stock code (e.g. 123456)
        fid_input_date_1: str = ""  # [Required] Input date (initial value: "")
) -> pd.DataFrame:
    """
    Retrieve daily program trading activity by domestic security.
    This endpoint mirrors the daily view in KIS eFriend Plus screen [0465], "Program Trading Trends by Security", also available under Domestic Quotes > Other Trading Flows > Program in the KIS mobile app.
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market code (J: KRX, NX: NXT, UN: consolidated)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)
        fid_input_date_1 (str): [Required] Input date (initial value: "")

    Returns:
        pd.DataFrame: Daily program trading trends by stock data
        
    Example:
        >>> df = program_trade_by_stock_daily("J", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/program-trade-by-stock-daily"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (ex. J:KRX,NX:NXT,UN:통합)")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (ex. 123456)")

    tr_id = "FHPPG04650201"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_INPUT_DATE_1": fid_input_date_1
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Stock screening results [domestic-stock-039]
##############################################################################################

def psearch_result(
        user_id: str,  # User's HTS ID
        seq: str  # User's screening criteria key
) -> pd.DataFrame:
    """
    List the stock screening conditions saved to the server in eFriend Plus screen [0110].
    Pass seq from the screening condition list API (/uapi/domestic-stock/v1/quotations/psearch-title) to the screening result API (/uapi/domestic-stock/v1/quotations/psearch-result).

    The API returns up to 100 results per condition to limit service load.

    The "Change Target" settings on HTS screen [0110] apply only to screening within that screen.

    If the response says "The query continues. Press Next", follow these steps.
    In eFriend Plus screen [0110], register the condition, click "Save User Conditions to Server" at the bottom left, then retry the API call.

    An error response with rt_cd "1" and msg_cd "MCA05918" reports an invalid security code.
    This response occurs when the screening condition matches no securities.
    
    Args:
        user_id (str): [Required] User's HTS ID
        seq (str): [Required] User condition key returned as seq by the screening condition list API

    Returns:
        pd.DataFrame: Stock screening results data
        
    Example:
        >>> df = psearch_result(user_id=trenv.my_htsid, seq="0")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/psearch-result"

    if user_id == "":
        raise ValueError("user_id is required")

    if seq == "":
        raise ValueError("seq is required (e.g. '종목조건검색 목록조회 API의 output인 'seq'을 이용')")

    tr_id = "HHKST03900400"  # Stock screening results

    params = {
        "user_id": user_id,  # User's HTS ID
        "seq": seq  # User's screening criteria key
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output2)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Saved stock screening criteria[domestic-stock-038]
##############################################################################################

def psearch_title(
        user_id: str  # [Required] User's HTS ID (e.g. U:sector)
) -> pd.DataFrame:
    """
    [Domestic Stocks] Market Analysis > Saved stock screening criteria[domestic-stock-038]
    List the stock screening conditions saved to the server in eFriend Plus screen [0110].
    Pass seq from the screening condition list API (/uapi/domestic-stock/v1/quotations/psearch-title) to the screening result API (/uapi/domestic-stock/v1/quotations/psearch-result).

    The API returns up to 100 results per condition to limit service load.

    The "Change Target" settings on HTS screen [0110] apply only to screening within that screen.

    If the response says "The query continues. Press Next", follow these steps.
    In eFriend Plus screen [0110], register the condition, click "Save User Conditions to Server" at the bottom left, then retry the API call.
    
    Args:
        user_id (str): [Required] User's HTS ID (e.g. U:sector)

    Returns:
        pd.DataFrame: Saved stock screening criteria data
        
    Example:
        >>> df = psearch_title(user_id=trenv.my_htsid)
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/psearch-title"

    if user_id == "":
        raise ValueError("user_id is required (e.g. 'U:업종')")

    tr_id = "HHKST03900300"  # Saved stock screening criteria

    params = {
        "user_id": user_id  # User's HTS ID
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output2)
        logging.info("Data fetch complete.")
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Basic Quotes > Domestic stock order book balance rankings[domestic-stock-089]
##############################################################################################

def quote_balance(
        fid_vol_cnt: str,  # Trading volume
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_div_cls_code: str,  # Classification code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None  # Accumulated DataFrame
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stock order book balance rankings[domestic-stock-089]
    Return domestic stock order book balance rankings as a DataFrame.
    
    Args:
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        fid_cond_mrkt_div_code (str): Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): Unique key( 20172 )
        fid_input_iscd (str): 0000: all, 0001: KOSPI, 1001: KOSDAQ, 2001: KOSPI 200
        fid_rank_sort_cls_code (str): 0: net buy order quantity, 1: net sell order quantity, 2: buy ratio, 3: sell ratio
        fid_div_cls_code (str): 0:all
        fid_trgt_cls_code (str): 0:all
        fid_trgt_exls_cls_code (str): 0:all
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        
    Returns:
        Optional[pd.DataFrame]: Domestic stock order book balance rankings data
        
    Example:
        >>> df = quote_balance(
        ...     fid_vol_cnt="",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20172",
        ...     fid_input_iscd="0000",
        ...     fid_rank_sort_cls_code="0",
        ...     fid_div_cls_code="0",
        ...     fid_trgt_cls_code="0",
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_input_price_2=""
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/quote-balance"
    # Validate required parameters
    if fid_cond_mrkt_div_code != "J":
        raise ValueError("조건 시장 분류 코드 확인요망!!!")
    if fid_cond_scr_div_code != "20172":
        raise ValueError("조건 화면 분류 코드 확인요망!!!")
    if fid_input_iscd not in ["0000", "0001", "1001", "2001"]:
        raise ValueError("입력 종목코드 확인요망!!!")
    if fid_rank_sort_cls_code not in ["0", "1", "2", "3"]:
        raise ValueError("순위 정렬 구분 코드 확인요망!!!")
    if fid_div_cls_code != "0":
        raise ValueError("분류 구분 코드 확인요망!!!")
    if fid_trgt_cls_code != "0":
        raise ValueError("대상 구분 코드 확인요망!!!")
    if fid_trgt_exls_cls_code != "0":
        raise ValueError("대상 제외 구분 코드 확인요망!!!")

    tr_id = "FHPST01720000"

    params = {
        "fid_vol_cnt": fid_vol_cnt,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_input_price_2": fid_input_price_2,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            print("Call Next")
            ka.smart_sleep()
            return quote_balance(
                fid_vol_cnt,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_rank_sort_cls_code,
                fid_div_cls_code,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                "N", dataframe
            )
        else:
            print("The End")
            return dataframe
    else:
        # Log the error
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Stock Information > Basic product information[v1_domestic-stock-029]
##############################################################################################

def search_info(
        pdno: str,  # Product code
        prdt_type_cd: str,  # Product type code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Basic product information[v1_domestic-stock-029]
    Return basic product information as a DataFrame.
    
    Args:
        pdno (str): Product code (e.g. '000660', 'KR4101SC0009', 'AAPL')
        prdt_type_cd (str): Product type code (e.g. '300', '301', '512')
        tr_cont (str): Pagination flag (blank by default)
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Basic product information data
        
    Example:
        >>> df = search_info('AAPL', '512')
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/search-info"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not pdno:
        logger.error("pdno is required. (e.g. '000660')")
        raise ValueError("pdno is required. (e.g. '000660')")

    if not prdt_type_cd:
        logger.error("prdt_type_cd is required. (e.g. '300')")
        raise ValueError("prdt_type_cd is required. (e.g. '300')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    # Set the API URL and transaction ID

    tr_id = "CTPF1604R"

    # Set the request parameters
    params = {
        "PDNO": pdno,
        "PRDT_TYPE_CD": prdt_type_cd,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    # Process the API response
    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return search_info(
                pdno,
                prdt_type_cd,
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
# [Domestic Stocks] Stock Information > Basic stock information[v1_domestic-stock-067]
##############################################################################################

def search_stock_info(
        prdt_type_cd: str,  # Product type code
        pdno: str,  # Product code
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Stock Information 
    Basic stock information[v1_domestic-stock-067]
    Return basic stock information as a DataFrame.
    
    Args:
        prdt_type_cd (str): 300: stocks, ETFs, ETNs, and ELWs, 301: futures and options, 302: bonds, 306: ELS
        pdno (str): Six-character security code. ETNs use a Q prefix (e.g. Q500001).
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Basic stock information data
        
    Example:
        >>> df = search_stock_info("300", "000660")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/search-stock-info"
    # Configure logging
    logger = logging.getLogger(__name__)

    # Validate required parameters
    if not prdt_type_cd:
        logger.error("prdt_type_cd is required. (e.g. '300')")
        raise ValueError("prdt_type_cd is required. (e.g. '300')")

    if not pdno:
        logger.error("pdno is required. (e.g. '000660')")
        raise ValueError("pdno is required. (e.g. '000660')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "CTPF1002R"

    params = {
        "PRDT_TYPE_CD": prdt_type_cd,
        "PDNO": pdno,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            output_data = res.getBody().output
            if not isinstance(output_data, list):
                output_data = [output_data]
            current_data = pd.DataFrame(output_data)
        else:
            current_data = pd.DataFrame()

        # Merge DataFrames
        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        # Check the pagination flag
        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":
            logger.info("Calling next page...")
            ka.smart_sleep()
            return search_stock_info(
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


##############################################################################################
# [Domestic Stocks] Rankings > Most shorted domestic stocks[domestic-stock-133]
##############################################################################################

def short_sale(
        fid_aply_rang_vol: str,  # FID Volume range limit
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_period_div_code: str,  # Query frequency (daily or monthly)
        fid_input_cnt_1: str,  # Query period (days)
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_trgt_cls_code: str,  # FID Inclusion filter code
        fid_aply_rang_prc_1: str,  # FID Price range limit 1
        fid_aply_rang_prc_2: str,  # FID Price range limit 2
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Most shorted domestic stocks[domestic-stock-133]
    Return most shorted domestic stocks as a DataFrame.
    
    Args:
        fid_aply_rang_vol (str): FID Volume range limit
        fid_cond_mrkt_div_code (str): Market code (stock J)
        fid_cond_scr_div_code (str): Unique key(20482)
        fid_input_iscd (str): 0000: all, 0001: KOSPI, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX 100, 3003: KOSDAQ 150
        fid_period_div_code (str): Query frequency (daily or monthly) D: daily, M: monthly
        fid_input_cnt_1 (str): Lookback code. Mode D: 0: 1 day, 1: 2 days, 2: 3 days, 3: 4 days, 4: 1 week, 9: 2 weeks, 14: 3 weeks. Mode M: 1: 1 month, 2: 2 months, 3: 3 months.
        fid_trgt_exls_cls_code (str): Exclusion filter code
        fid_trgt_cls_code (str): FID Inclusion filter code
        fid_aply_rang_prc_1 (str): FID Price range limit 1
        fid_aply_rang_prc_2 (str): FID Price range limit 2
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Most shorted domestic stocks data
        
    Example:
        >>> df = short_sale(
        ...     fid_aply_rang_vol="1000",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20482",
        ...     fid_input_iscd="0000",
        ...     fid_period_div_code="D",
        ...     fid_input_cnt_1="0",
        ...     fid_trgt_exls_cls_code="",
        ...     fid_trgt_cls_code="",
        ...     fid_aply_rang_prc_1="1000",
        ...     fid_aply_rang_prc_2="5000"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/short-sale"
    # Validate required parameters
    if not fid_cond_mrkt_div_code:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        return None
    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20482')")
        return None
    if not fid_input_iscd:
        logger.error("fid_input_iscd is required. (e.g. '0000')")
        return None
    if not fid_period_div_code:
        logger.error("fid_period_div_code is required. (e.g. 'D')")
        return None
    if not fid_input_cnt_1:
        logger.error("fid_input_cnt_1 is required. (e.g. '0')")
        return None

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST04820000"

    params = {
        "FID_APLY_RANG_VOL": fid_aply_rang_vol,
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_PERIOD_DIV_CODE": fid_period_div_code,
        "FID_INPUT_CNT_1": fid_input_cnt_1,
        "FID_TRGT_EXLS_CLS_CODE": fid_trgt_exls_cls_code,
        "FID_TRGT_CLS_CODE": fid_trgt_cls_code,
        "FID_APLY_RANG_PRC_1": fid_aply_rang_prc_1,
        "FID_APLY_RANG_PRC_2": fid_aply_rang_prc_2,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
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
            return short_sale(
                fid_aply_rang_vol,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_period_div_code,
                fid_input_cnt_1,
                fid_trgt_exls_cls_code,
                fid_trgt_cls_code,
                fid_aply_rang_prc_1,
                fid_aply_rang_prc_2,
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
# [Domestic Stocks] Rankings > Most watched domestic stocks[v1_domestic-stock-102]
##############################################################################################

def top_interest_stock(
        fid_input_iscd_2: str,  # Input stock code 2
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        fid_vol_cnt: str,  # Trading volume
        fid_div_cls_code: str,  # Classification code
        fid_input_cnt_1: str,  # Input count 1
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Most watched domestic stocks[v1_domestic-stock-102]
    Return most watched domestic stocks as a DataFrame.
    
    Args:
        fid_input_iscd_2 (str): 000000 : Required input
        fid_cond_mrkt_div_code (str): Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): Unique key(20180)
        fid_input_iscd (str): 0000 for all securities, 0001 for KRX, 1001 for KOSDAQ, and 2001 for KOSPI 200
        fid_trgt_cls_code (str): 0 : all
        fid_trgt_exls_cls_code (str): 0 : all
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        fid_div_cls_code (str): 0: all, 1: issues under supervision, 2: investment caution, 3: investment warning, 4: preliminary investment risk, 5: investment risk, 6: common shares, 7: preferred shares
        fid_input_cnt_1 (str): Starting rank (1 to start at rank 1, 10 to start at rank 10)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Most watched domestic stocks data
        
    Example:
        >>> df = top_interest_stock(
        ...     fid_input_iscd_2="000000",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20180",
        ...     fid_input_iscd="0000",
        ...     fid_trgt_cls_code="0",
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_input_price_2="",
        ...     fid_vol_cnt="",
        ...     fid_div_cls_code="0",
        ...     fid_input_cnt_1="1"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/top-interest-stock"
    # Validate required parameters
    if not fid_input_iscd_2:
        logger.error("fid_input_iscd_2 is required. (e.g. '000000')")
        raise ValueError("fid_input_iscd_2 is required. (e.g. '000000')")
    if fid_cond_mrkt_div_code not in ['J']:
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        raise ValueError("fid_cond_mrkt_div_code is required. (e.g. 'J')")
    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20180')")
        raise ValueError("fid_cond_scr_div_code is required. (e.g. '20180')")
    if fid_input_iscd not in ['0000', '0001', '1001', '2001']:
        logger.error("fid_input_iscd is required. (e.g. '0000', '0001', '1001', '2001')")
        raise ValueError("fid_input_iscd is required. (e.g. '0000', '0001', '1001', '2001')")
    if fid_div_cls_code not in ['0', '1', '2', '3', '4', '5', '6', '7']:
        logger.error("fid_div_cls_code is required. (e.g. '0', '1', '2', '3', '4', '5', '6', '7')")
        raise ValueError("fid_div_cls_code is required. (e.g. '0', '1', '2', '3', '4', '5', '6', '7')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST01800000"

    params = {
        "fid_input_iscd_2": fid_input_iscd_2,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_input_price_2": fid_input_price_2,
        "fid_vol_cnt": fid_vol_cnt,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_cnt_1": fid_input_cnt_1,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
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
            return top_interest_stock(
                fid_input_iscd_2,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_trgt_cls_code,
                fid_trgt_exls_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                fid_vol_cnt,
                fid_div_cls_code,
                fid_input_cnt_1,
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
# [Domestic Stocks] Rankings > Domestic stocks most traded through KIS[v1_domestic-stock-104]
##############################################################################################

def traded_by_company(
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_div_cls_code: str,  # Classification code
        fid_rank_sort_cls_code: str,  # Ranking sort code
        fid_input_date_1: str,  # Input date 1
        fid_input_date_2: str,  # Input date 2
        fid_input_iscd: str,  # Input stock code
        fid_trgt_cls_code: str,  # Inclusion filter code
        fid_aply_rang_vol: str,  # Volume range limit
        fid_aply_rang_prc_2: str,  # Price range limit 2
        fid_aply_rang_prc_1: str,  # Price range limit 1
        tr_cont: str = "",  # Pagination flag
        dataframe: Optional[pd.DataFrame] = None,  # Accumulated DataFrame
        depth: int = 0,  # Current recursion depth
        max_depth: int = 10  # Maximum recursion depth
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stocks most traded through KIS[v1_domestic-stock-104]
    Return domestic stocks most traded through KIS as a DataFrame.
    
    Args:
        fid_trgt_exls_cls_code (str): 0: all
        fid_cond_mrkt_div_code (str): Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): Unique key(20186)
        fid_div_cls_code (str): 0: all, 1: issues under supervision, 2: investment caution, 3: investment warning, 4: preliminary investment risk, 5: investment risk, 6: common shares, 7: preferred shares
        fid_rank_sort_cls_code (str): 0:top sell volume,1:top buy volume
        fid_input_date_1 (str): Start date
        fid_input_date_2 (str): End date
        fid_input_iscd (str): 0000: all, 0001: KRX, 1001: KOSDAQ, 2001: KOSPI 200, 4001: KRX 100
        fid_trgt_cls_code (str): 0: all
        fid_aply_rang_vol (str): 0: all, 100: 100 shares or more
        fid_aply_rang_prc_2 (str): maximum price
        fid_aply_rang_prc_1 (str): minimum price
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stocks most traded through KIS data
        
    Example:
        >>> df = traded_by_company(
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20186",
        ...     fid_div_cls_code="0",
        ...     fid_rank_sort_cls_code="0",
        ...     fid_input_date_1="20240314",
        ...     fid_input_date_2="20240315",
        ...     fid_input_iscd="0000",
        ...     fid_trgt_cls_code="0",
        ...     fid_aply_rang_vol="0",
        ...     fid_aply_rang_prc_2="",
        ...     fid_aply_rang_prc_1=""
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/traded-by-company"
    # Validate required parameters
    if not fid_trgt_exls_cls_code:
        logger.error("fid_trgt_exls_cls_code is required. (e.g. '0')")
        return None
    if fid_cond_mrkt_div_code != "J":
        logger.error("fid_cond_mrkt_div_code is required. (e.g. 'J')")
        return None
    if not fid_cond_scr_div_code:
        logger.error("fid_cond_scr_div_code is required. (e.g. '20186')")
        return None
    if fid_div_cls_code not in ["0", "1", "2", "3", "4", "5", "6", "7"]:
        logger.error("fid_div_cls_code is required. (e.g. '0', '1', '2', '3', '4', '5', '6', '7')")
        return None
    if fid_rank_sort_cls_code not in ["0", "1"]:
        logger.error("fid_rank_sort_cls_code is required. (e.g. '0', '1')")
        return None
    if not fid_input_date_1:
        logger.error("fid_input_date_1 is required.")
        return None
    if not fid_input_date_2:
        logger.error("fid_input_date_2 is required.")
        return None
    if fid_input_iscd not in ["0000", "0001", "1001", "2001", "4001"]:
        logger.error("fid_input_iscd is required. (e.g. '0000', '0001', '1001', '2001', '4001')")
        return None
    if not fid_trgt_cls_code:
        logger.error("fid_trgt_cls_code is required. (e.g. '0')")
        return None
    if fid_aply_rang_vol not in ["0", "100"]:
        logger.error("fid_aply_rang_vol is required. (e.g. '0', '100')")
        return None

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST01860000"

    params = {
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_rank_sort_cls_code": fid_rank_sort_cls_code,
        "fid_input_date_1": fid_input_date_1,
        "fid_input_date_2": fid_input_date_2,
        "fid_input_iscd": fid_input_iscd,
        "fid_trgt_cls_code": fid_trgt_cls_code,
        "fid_aply_rang_vol": fid_aply_rang_vol,
        "fid_aply_rang_prc_2": fid_aply_rang_prc_2,
        "fid_aply_rang_prc_1": fid_aply_rang_prc_1,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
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
            return traded_by_company(
                fid_trgt_exls_cls_code,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_div_cls_code,
                fid_rank_sort_cls_code,
                fid_input_date_1,
                fid_input_date_2,
                fid_input_iscd,
                fid_trgt_cls_code,
                fid_aply_rang_vol,
                fid_aply_rang_prc_2,
                fid_aply_rang_prc_1,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Handle API errors
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Market Analysis > Domestic stock trade proportions by execution value [domestic-stock-192]
##############################################################################################

def tradprt_byamt(
        fid_cond_mrkt_div_code: str,  # [Required] Market filter code (e.g. J)
        fid_cond_scr_div_code: str,  # [Required] Screen filter code (e.g. 11119)
        fid_input_iscd: str  # [Required] Input stock code (e.g. 123456)
) -> pd.DataFrame:
    """
    Retrieve the trading mix by execution value for domestic stocks.
    This endpoint mirrors the upper table in KIS eFriend Plus screen [0135], "Trading Mix by Execution Value".
    
    Args:
        fid_cond_mrkt_div_code (str): [Required] Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): [Required] Screen filter code (e.g. 11119)
        fid_input_iscd (str): [Required] Input stock code (e.g. 123456)

    Returns:
        pd.DataFrame: Domestic stock trade proportions by execution value data
        
    Example:
        >>> df = tradprt_byamt("J", "11119", "005930")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/tradprt-byamt"

    if fid_cond_mrkt_div_code == "":
        raise ValueError("fid_cond_mrkt_div_code is required (e.g. 'J')")

    if fid_cond_scr_div_code == "":
        raise ValueError("fid_cond_scr_div_code is required (e.g. '11119')")

    if fid_input_iscd == "":
        raise ValueError("fid_input_iscd is required (e.g. '123456')")

    tr_id = "FHKST111900C0"

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd
    }

    res = ka._url_fetch(api_url, tr_id, "", params)

    if res.isOK():
        current_data = pd.DataFrame(res.getBody().output)
        return current_data
    else:
        res.printError(url=api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Domestic stocks ranked by execution strength[v1_domestic-stock-101]
##############################################################################################

def volume_power(
        fid_trgt_exls_cls_code: str,  # Exclusion filter code
        fid_cond_mrkt_div_code: str,  # Market filter code
        fid_cond_scr_div_code: str,  # Screen filter code
        fid_input_iscd: str,  # Input stock code
        fid_div_cls_code: str,  # Classification code
        fid_input_price_1: str,  # Input price 1
        fid_input_price_2: str,  # Input price 2
        fid_vol_cnt: str,  # Trading volume
        fid_trgt_cls_code: str,  # Inclusion filter code
        tr_cont: str = "",
        dataframe: Optional[pd.DataFrame] = None,
        depth: int = 0,
        max_depth: int = 10
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings 
    Domestic stocks ranked by execution strength[v1_domestic-stock-101]
    Return domestic stocks ranked by execution strength as a DataFrame.
    
    Args:
        fid_trgt_exls_cls_code (str): 0 : all
        fid_cond_mrkt_div_code (str): Market code (J: KRX, NX: NXT)
        fid_cond_scr_div_code (str): Unique key( 20168 )
        fid_input_iscd (str): 0000 for all securities, 0001 for KRX, 1001 for KOSDAQ, and 2001 for KOSPI 200
        fid_div_cls_code (str): 0: all,  1: common stock 2: preferred stock
        fid_input_price_1 (str): Minimum price. Leave blank to include all prices.
        fid_input_price_2 (str): Maximum price. Leave blank to include all prices.
        fid_vol_cnt (str): Minimum trading volume. Leave blank for all volumes.
        fid_trgt_cls_code (str): 0 : all
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        depth (int): Current recursion depth
        max_depth (int): Maximum recursion depth (default: 10)
        
    Returns:
        Optional[pd.DataFrame]: Domestic stocks ranked by execution strength data
        
    Example:
        >>> df = volume_power(
        ...     fid_trgt_exls_cls_code="0",
        ...     fid_cond_mrkt_div_code="J",
        ...     fid_cond_scr_div_code="20168",
        ...     fid_input_iscd="0000",
        ...     fid_div_cls_code="0",
        ...     fid_input_price_1="",
        ...     fid_input_price_2="",
        ...     fid_vol_cnt="",
        ...     fid_trgt_cls_code="0"
        ... )
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/ranking/volume-power"
    # Validate required parameters
    if not fid_trgt_exls_cls_code:
        logger.error("fid_trgt_exls_cls_code is required. (e.g. '0')")
        raise ValueError("fid_trgt_exls_cls_code is required. (e.g. '0')")
    if fid_cond_mrkt_div_code != "J":
        logger.error("fid_cond_mrkt_div_code must be 'J'.")
        raise ValueError("fid_cond_mrkt_div_code must be 'J'.")
    if fid_cond_scr_div_code != "20168":
        logger.error("fid_cond_scr_div_code must be '20168'.")
        raise ValueError("fid_cond_scr_div_code must be '20168'.")
    if fid_input_iscd not in ["0000", "0001", "1001", "2001"]:
        logger.error("fid_input_iscd must be one of ['0000', '0001', '1001', '2001'].")
        raise ValueError("fid_input_iscd must be one of ['0000', '0001', '1001', '2001'].")
    if fid_div_cls_code not in ["0", "1", "2"]:
        logger.error("fid_div_cls_code must be one of ['0', '1', '2'].")
        raise ValueError("fid_div_cls_code must be one of ['0', '1', '2'].")
    if not fid_trgt_cls_code:
        logger.error("fid_trgt_cls_code is required. (e.g. '0')")
        raise ValueError("fid_trgt_cls_code is required. (e.g. '0')")

    # Check the maximum recursion depth
    if depth >= max_depth:
        logger.warning("Maximum recursion depth (%d) reached. Stopping further requests.", max_depth)
        return dataframe if dataframe is not None else pd.DataFrame()

    tr_id = "FHPST01680000"

    params = {
        "fid_trgt_exls_cls_code": fid_trgt_exls_cls_code,
        "fid_cond_mrkt_div_code": fid_cond_mrkt_div_code,
        "fid_cond_scr_div_code": fid_cond_scr_div_code,
        "fid_input_iscd": fid_input_iscd,
        "fid_div_cls_code": fid_div_cls_code,
        "fid_input_price_1": fid_input_price_1,
        "fid_input_price_2": fid_input_price_2,
        "fid_vol_cnt": fid_vol_cnt,
        "fid_trgt_cls_code": fid_trgt_cls_code,
    }

    # Call the API
    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        # Process the response data
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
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
            return volume_power(
                fid_trgt_exls_cls_code,
                fid_cond_mrkt_div_code,
                fid_cond_scr_div_code,
                fid_input_iscd,
                fid_div_cls_code,
                fid_input_price_1,
                fid_input_price_2,
                fid_vol_cnt,
                fid_trgt_cls_code,
                "N", dataframe, depth + 1, max_depth
            )
        else:
            logger.info("Data fetch complete.")
            return dataframe
    else:
        # Handle API errors
        logger.error("API call failed: %s - %s", res.getErrorCode(), res.getErrorMessage())
        res.printError(api_url)
        return pd.DataFrame()


##############################################################################################
# [Domestic Stocks] Rankings > Volume rankings[v1_domestic-stock-047]
##############################################################################################

def volume_rank(
        fid_cond_mrkt_div_code: str,  # Required: Market filter code
        fid_cond_scr_div_code: str,  # Required: Screen filter code
        fid_input_iscd: str,  # Required: Input stock code
        fid_div_cls_code: str,  # Required: Classification code
        fid_blng_cls_code: str,  # Required: Affiliation code
        fid_trgt_cls_code: str,  # Required: Inclusion filter code
        fid_trgt_exls_cls_code: str,  # Required: Exclusion filter code
        fid_input_price_1: str,  # Required: Input price 1
        fid_input_price_2: str,  # Required: Input price 2
        fid_vol_cnt: str,  # Required: Trading volume
        fid_input_date_1: str,  # Required: Input date 1
        tr_cont: str = "",  # Optional: Pagination flag
        dataframe: Optional[pd.DataFrame] = None  # Optional: Accumulated DataFrame
) -> Optional[pd.DataFrame]:
    """
    [Domestic Stocks] Rankings
    Rankings[v1_domestic-stock-047]
    Return rankings as a DataFrame.
    
    Args:
        fid_cond_mrkt_div_code (str): Market code ("J": KRX, "NX": NXT, "UN": consolidated, "W": ELW)
        fid_cond_scr_div_code (str): Screen filter code ("20171")
        fid_input_iscd (str): Security code ("0000": all, other values: sector code)
        fid_div_cls_code (str): Classification ("0": all, "1": common shares, "2": preferred shares)
        fid_blng_cls_code (str): Ranking metric ("0": average volume, "1": volume growth, "2": average volume turnover, "3": trading value, "4": average trading value turnover)
        fid_trgt_cls_code (str): Nine binary flags "1" or "0". In order, cash margin 30%, 40%, 50%, 60%, and 100%, then credit collateral 30%, 40%, 50%, and 60%.
        fid_trgt_exls_cls_code (str): Ten binary flags "1" or "0". In order, investment risk/warning/caution, supervised issue, liquidation trading, disclosure violations, preferred share, trading halt, ETF, ETN, no margin orders, and SPAC.
        fid_input_price_1 (str): Minimum price. Leave blank for no lower limit.
        fid_input_price_2 (str): Maximum price. Leave blank for no upper limit.
        fid_vol_cnt (str): Minimum trading volume. Leave blank for no minimum.
        fid_input_date_1 (str): Input date 1 (blank)
        tr_cont (str): Pagination flag
        dataframe (Optional[pd.DataFrame]): Accumulated DataFrame
        
    Returns:
        pd.DataFrame: Rankings data
        
    Example:
        >>> df = volume_rank(fid_cond_mrkt_div_code="J", fid_cond_scr_div_code="20171", fid_input_iscd="0000", fid_div_cls_code="0", fid_blng_cls_code="0", fid_trgt_cls_code="111111111", fid_trgt_exls_cls_code="0000000000", fid_input_price_1="0", fid_input_price_2="1000000", fid_vol_cnt="100000", fid_input_date_1="")
        >>> print(df)
    """
    api_url = "/uapi/domestic-stock/v1/quotations/volume-rank"
    if fid_cond_mrkt_div_code not in ["J", "NX", "UN", "W"]:
        raise ValueError("조건 시장 분류 코드 확인요망!!!")

    if fid_cond_scr_div_code != "20171":
        raise ValueError("조건 화면 분류 코드 확인요망!!!")

    if fid_input_iscd == "":  # "0000" is valid and selects all stocks
        raise ValueError("입력 종목코드 확인요망!!!")

    if fid_div_cls_code not in ["0", "1", "2"]:
        raise ValueError("분류 구분 코드 확인요망!!!")

    if fid_blng_cls_code not in ["0", "1", "2", "3", "4"]:
        raise ValueError("소속 구분 코드 확인요망!!!")

    # The API requires six zeros here despite the documented length
    # if len(fid_trgt_cls_code) != 9 or not (all(c == '0' for c in fid_trgt_cls_code) or all(c == '1' for c in fid_trgt_cls_code)):
    #     raise ValueError("Check the inclusion filter code")

    # if len(fid_trgt_exls_cls_code) != 10 or not (all(c == '0' for c in fid_trgt_exls_cls_code) or all(c == '1' for c in fid_trgt_exls_cls_code)):
    #     raise ValueError("Check the exclusion filter code")

    tr_id = "FHPST01710000"  # Volume rankings

    params = {
        "FID_COND_MRKT_DIV_CODE": fid_cond_mrkt_div_code,
        "FID_COND_SCR_DIV_CODE": fid_cond_scr_div_code,
        "FID_INPUT_ISCD": fid_input_iscd,
        "FID_DIV_CLS_CODE": fid_div_cls_code,
        "FID_BLNG_CLS_CODE": fid_blng_cls_code,
        "FID_TRGT_CLS_CODE": fid_trgt_cls_code,
        "FID_TRGT_EXLS_CLS_CODE": fid_trgt_exls_cls_code,
        "FID_INPUT_PRICE_1": fid_input_price_1,
        "FID_INPUT_PRICE_2": fid_input_price_2,
        "FID_VOL_CNT": fid_vol_cnt,
        "FID_INPUT_DATE_1": fid_input_date_1
    }

    res = ka._url_fetch(api_url, tr_id, tr_cont, params)

    if res.isOK():
        if hasattr(res.getBody(), 'output'):
            current_data = pd.DataFrame(res.getBody().output)
        else:
            current_data = pd.DataFrame()

        if dataframe is not None:
            dataframe = pd.concat([dataframe, current_data], ignore_index=True)
        else:
            dataframe = current_data

        tr_cont = res.getHeader().tr_cont

        if tr_cont == "M":  # Another page is available
            print("Call Next")
            ka.smart_sleep()  # Pause between requests to reduce API load
            return volume_rank(
                fid_cond_mrkt_div_code, fid_cond_scr_div_code, fid_input_iscd,
                fid_div_cls_code, fid_blng_cls_code, fid_trgt_cls_code,
                fid_trgt_exls_cls_code, fid_input_price_1, fid_input_price_2,
                fid_vol_cnt, fid_input_date_1, "N", dataframe
            )
        else:
            print("The End")
            return dataframe
    else:
        res.printError(api_url)
        return pd.DataFrame()
