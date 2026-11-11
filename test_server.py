import unittest
import json
from server import app

class AuraStockAPITestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_homepage(self):
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'AuraStock', response.data)

    def test_inventory_list(self):
        response = self.app.get('/api/inventory')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('items', data)
        self.assertGreater(len(data['items']), 0)

    def test_kpis(self):
        response = self.app.get('/api/analytics/kpis')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('total_valuation', data)
        self.assertIn('health_score', data)

    def test_sales_trend(self):
        response = self.app.get('/api/analytics/sales-trend?days=7')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data['labels']), 7)
        self.assertEqual(len(data['revenue']), 7)

    def test_forecast(self):
        response = self.app.get('/api/analytics/forecast')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('items', data)
        self.assertIn('summary', data)

    def test_alerts_and_restock(self):
        response = self.app.get('/api/alerts/low-stock')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('alerts', data)

    def test_checkout(self):
        # Fetch first item
        inv_res = self.app.get('/api/inventory')
        inv_data = json.loads(inv_res.data)
        first_item = inv_data['items'][0]
        
        checkout_payload = {
            "items": [{"item_id": first_item["id"], "quantity": 1}],
            "user_id": 1,
            "customer_name": "Test Suite Customer",
            "payment_method": "Card",
            "discount_percent": 10.0,
            "tax_percent": 5.0
        }
        res = self.app.post('/api/billing/checkout', data=json.dumps(checkout_payload), content_type='application/json')
        self.assertEqual(res.status_code, 200)
        res_data = json.loads(res.data)
        self.assertTrue(res_data['success'])
        self.assertIn('receipt', res_data)
        self.assertIn('receipt_id', res_data['receipt'])

    def test_export_csv(self):
        response = self.app.get('/api/export/csv')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'text/csv')

if __name__ == '__main__':
    unittest.main()
