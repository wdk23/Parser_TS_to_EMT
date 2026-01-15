import os
import cloudpss

if __name__ == '__main__':
    os.environ['CLOUDPSS_API_URL'] = 'https://cloudpss.net/'
    cloudpss.setToken('eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6MTE1MDEsInVzZXJuYW1lIjoid2FuZ2RrMjMiLCJzY29wZXMiOlsibW9kZWw6OTgzNjciLCJmdW5jdGlvbjo5ODM2NyIsImFwcGxpY2F0aW9uOjMyODMxIl0sInJvbGVzIjpbIndhbmdkazIzIl0sInR5cGUiOiJhcHBseSIsImV4cCI6MTc4MDMwMjczNywibm90ZSI6InRzX2VtdF9wYXJzZXIiLCJpYXQiOjE3NjQ3NTA3Mzd9.EyTVg9U2j9PodugSLO1LWkJ1s9fFtJu2uQZ9Xzz1Y2JDQwDueTWwy0YuMGxX2Ndc-DbfSY9yMG7DQ23tWMFDfw')
    model = cloudpss.Model.fetch('model/wangdk23/IEEE39')
    base_path="./data/ts_data_ieee39"
    buses=model.getComponentsByRid('model/CloudPSS/_newBus_3p')
    for bus in buses:
        pass