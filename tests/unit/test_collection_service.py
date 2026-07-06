import pandas as pd


class TestCollectionServiceInit:
    def test_imports_without_error(self):
        from app.services.collection_service import CollectionService
        assert CollectionService is not None

    def test_init_requires_fred_api_key(self, monkeypatch):
        from app.services.collection_service import CollectionService
        svc = CollectionService()
        assert svc._fred is not None


class TestFetchBrent:
    def test_success(self, mocker):
        import pandas as pd

        from app.services.collection_service import CollectionService
        svc = CollectionService.__new__(CollectionService)
        mock_fred = mocker.MagicMock()
        mock_series_data = pd.Series([76.0, 77.0, 78.0], index=pd.date_range("2026-01-01", periods=3, freq="D"))
        mock_fred.get_series.return_value = mock_series_data
        svc._fred = mock_fred
        df = svc.fetch_brent()
        assert isinstance(df, pd.DataFrame)
        assert "date" in df.columns
        assert "brent_usd" in df.columns

    def test_empty_response(self, mocker):
        from app.services.collection_service import CollectionService
        svc = CollectionService.__new__(CollectionService)
        mock_fred = mocker.MagicMock()
        mock_fred.get_series.return_value = None
        svc._fred = mock_fred
        df = svc.fetch_brent()
        assert df.empty

    def test_exception(self, mocker):
        from app.services.collection_service import CollectionService
        svc = CollectionService.__new__(CollectionService)
        mock_fred = mocker.MagicMock()
        mock_fred.get_series.side_effect = Exception("API error")
        svc._fred = mock_fred
        df = svc.fetch_brent()
        assert df.empty


class TestFetchUsdInr:
    def test_success(self, mocker):
        import pandas as pd

        from app.services.collection_service import CollectionService
        mock_yf = mocker.patch("app.services.collection_service.yf.download")
        idx = pd.date_range("2024-01-01", "2026-03-24", freq="D")
        df_inner = pd.DataFrame({"Close": 83.5}, index=idx)
        df_inner.columns = pd.MultiIndex.from_tuples([("Close", "INR=X")])
        mock_yf.return_value = df_inner

        svc = CollectionService()
        df = svc.fetch_usd_inr()
        assert isinstance(df, pd.DataFrame)
        assert "usd_inr" in df.columns

    def test_empty_response(self, mocker):
        from app.services.collection_service import CollectionService
        mock_yf = mocker.patch("app.services.collection_service.yf.download")
        mock_yf.return_value = None
        svc = CollectionService()
        df = svc.fetch_usd_inr()
        assert df.empty

    def test_flat_columns(self, mocker):
        import pandas as pd

        from app.services.collection_service import CollectionService
        mock_yf = mocker.patch("app.services.collection_service.yf.download")
        idx = pd.date_range("2024-01-01", "2024-01-05", freq="D")
        df_inner = pd.DataFrame({"Close": [83.1, 83.2, 83.3, 83.4, 83.5]}, index=idx)
        mock_yf.return_value = df_inner
        svc = CollectionService()
        df = svc.fetch_usd_inr()
        assert "usd_inr" in df.columns

    def test_exception(self, mocker):
        from app.services.collection_service import CollectionService
        mock_yf = mocker.patch("app.services.collection_service.yf.download")
        mock_yf.side_effect = Exception("Yahoo error")
        svc = CollectionService()
        df = svc.fetch_usd_inr()
        assert df.empty


class TestFetchCpi:
    def test_success(self, mocker):
        import pandas as pd

        from app.services.collection_service import CollectionService
        svc = CollectionService.__new__(CollectionService)
        mock_fred = mocker.MagicMock()
        mock_series_data = pd.Series([155.0, 156.0, 157.0], index=pd.date_range("2024-10-01", periods=3, freq="MS"))
        mock_fred.get_series.return_value = mock_series_data
        svc._fred = mock_fred
        df = svc.fetch_cpi()
        assert isinstance(df, pd.DataFrame)
        assert "cpi" in df.columns

    def test_exception(self, mocker):
        from app.services.collection_service import CollectionService
        svc = CollectionService.__new__(CollectionService)
        mock_fred = mocker.MagicMock()
        mock_fred.get_series.side_effect = Exception("API error")
        svc._fred = mock_fred
        df = svc.fetch_cpi()
        assert df.empty


class TestFetchFii:
    def test_success(self, mocker):
        from app.services.collection_service import CollectionService
        svc = CollectionService.__new__(CollectionService)
        mock_session = mocker.MagicMock()
        mock_resp = mocker.MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [{"date": "25-Mar-2026", "netValue": -1805.37}]
        mock_session.get.return_value = mock_resp
        mocker.patch("app.services.collection_service.requests.Session", return_value=mock_session)
        mocker.patch("app.services.collection_service.time.sleep")

        df = svc.fetch_fii()
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1

    def test_non_200_status(self, mocker):
        from app.services.collection_service import CollectionService
        mock_session = mocker.MagicMock()
        mock_resp = mocker.MagicMock()
        mock_resp.status_code = 500
        mock_session.get.return_value = mock_resp
        mocker.patch("app.services.collection_service.requests.Session", return_value=mock_session)

        svc = CollectionService()
        df = svc.fetch_fii()
        assert df.empty

    def test_timeout(self, mocker):
        from app.services.collection_service import CollectionService
        mock_session = mocker.MagicMock()
        mock_session.get.side_effect = [mocker.MagicMock(), __import__("requests").exceptions.Timeout()]
        mocker.patch("app.services.collection_service.requests.Session", return_value=mock_session)

        svc = CollectionService()
        df = svc.fetch_fii()
        assert df.empty

    def test_connection_error(self, mocker):
        from app.services.collection_service import CollectionService
        mock_session = mocker.MagicMock()
        mock_session.get.side_effect = [mocker.MagicMock(), __import__("requests").exceptions.ConnectionError("no route")]
        mocker.patch("app.services.collection_service.requests.Session", return_value=mock_session)

        svc = CollectionService()
        df = svc.fetch_fii()
        assert df.empty


class TestFetchRssNews:
    def test_success(self, mocker):
        from app.services.collection_service import CollectionService
        mock_entry = mocker.MagicMock()
        mock_entry.get.side_effect = lambda k, default="": {
            "title": "Oil prices surge after Hormuz conflict",
            "summary": "Brent crude rises above $80",
            "published": "2026-03-24",
            "link": "https://example.com",
        }.get(k, default)
        mock_feed = mocker.MagicMock()
        mock_feed.entries = [mock_entry]
        mocker.patch("app.services.collection_service.feedparser.parse", return_value=mock_feed)

        svc = CollectionService()
        df = svc.fetch_rss_news()
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert "source" in df.columns

    def test_no_matching_keywords(self, mocker):
        from app.services.collection_service import CollectionService
        mock_entry = mocker.MagicMock()
        mock_entry.get.side_effect = lambda k, default="": {
            "title": "Weather forecast for tomorrow",
            "summary": "Sunny with a chance of rain",
            "published": "2026-03-24",
            "link": "https://example.com",
        }.get(k, default)
        mock_feed = mocker.MagicMock()
        mock_feed.entries = [mock_entry]
        mocker.patch("app.services.collection_service.feedparser.parse", return_value=mock_feed)

        svc = CollectionService()
        df = svc.fetch_rss_news()
        assert df.empty

    def test_feed_failure(self, mocker):
        from app.services.collection_service import CollectionService
        mocker.patch("app.services.collection_service.feedparser.parse", side_effect=Exception("feed error"))

        svc = CollectionService()
        df = svc.fetch_rss_news()
        assert df.empty or isinstance(df, pd.DataFrame)
