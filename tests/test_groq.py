import unittest, os, httpx
from unittest.mock import patch
from app.agents import plan
from app.queryplan import get_plan

@patch.dict(os.environ,{'GROQ_API_KEY':' mock-key ','GROQ_MODEL':'openai/gpt-oss-20b'})
class Groq(unittest.TestCase):
    @patch('httpx.post')
    def test_classifier(self,post):
        post.return_value.json.return_value={'choices':[{'message':{'content':'{"intent":"comparison"}'}}]}
        self.assertEqual(plan('Compare revenue',True),('comparison','Groq intent classifier'))
        self.assertEqual(post.call_args.kwargs['headers']['Authorization'],'Bearer mock-key')
    @patch('httpx.post')
    def test_failures(self,post):
        for code in [401,403,404,429,503]:
            post.return_value=httpx.Response(code,request=httpx.Request('POST','https://example.invalid'),text='mock-key')
            for _,mode in [plan('Compare revenue',True),get_plan('Top 5 categories',True)]:
                self.assertIn(str(code),mode)
                self.assertNotIn('mock-key',mode)
    @patch('httpx.post',side_effect=httpx.ReadTimeout('mock-key'))
    def test_timeout(self,post):
        self.assertIn('timeout',plan('Compare revenue',True)[1])
