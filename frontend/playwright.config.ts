{
  "use": [
    {
      "name": "chromium",
      "channel": "chrome"
    }
  ],
  "projects": [
    {
      "name": "chromium",
      "use": {
        "browserName": "chromium",
        "headless": true,
        "viewport": { "width": 1280, "height": 720 },
        "ignoreHTTPSErrors": true
      },
      "testMatch": ["**/*.e2e.ts"]
    }
  ]
}