import { useEffect, useMemo, useState } from 'react'
import {
  Chart as ChartJS,
  CategoryScale,
  ChartOptions,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js'
import { Line } from 'react-chartjs-2'

import { api, setAuthToken } from './api/client'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend, Filler)

type ForecastPoint = {
  day: string
  units: number
  lower: number
  upper: number
}

type SimulationPoint = {
  day: number
  stock: number
}

export default function App() {
  const [activeTab, setActiveTab] = useState<
    'auth' | 'overview' | 'upload' | 'forecast' | 'inventory' | 'simulation'
  >('auth')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'))
  const [status, setStatus] = useState<string>('')
  const [error, setError] = useState<string>('')
  const [authLoading, setAuthLoading] = useState(false)

  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [uploadResult, setUploadResult] = useState<string>('')
  const [uploadLoading, setUploadLoading] = useState(false)

  const [productId, setProductId] = useState('PROD_001')
  const [horizonDays, setHorizonDays] = useState(30)
  const [forecast, setForecast] = useState<ForecastPoint[]>([])
  const [forecastReason, setForecastReason] = useState('')
  const [trainLoading, setTrainLoading] = useState(false)
  const [predictLoading, setPredictLoading] = useState(false)

  const [inventoryProductId, setInventoryProductId] = useState('PROD_001')
  const [stockOnHand, setStockOnHand] = useState(300)
  const [inventoryStatus, setInventoryStatus] = useState('')
  const [inventoryLoading, setInventoryLoading] = useState(false)

  const [disruptionDays, setDisruptionDays] = useState(10)
  const [simulation, setSimulation] = useState<SimulationPoint[]>([])
  const [stockoutDay, setStockoutDay] = useState<number | null>(null)
  const [revenueLost, setRevenueLost] = useState<number | null>(null)
  const [simulateLoading, setSimulateLoading] = useState(false)

  const hasToken = Boolean(token)
  const isBusy =
    authLoading || uploadLoading || trainLoading || predictLoading || inventoryLoading || simulateLoading
  const loadingLabel = useMemo(() => {
    if (authLoading) return 'Authenticating...'
    if (uploadLoading) return 'Uploading...'
    if (trainLoading) return 'Training model...'
    if (predictLoading) return 'Generating forecast...'
    if (inventoryLoading) return 'Saving inventory...'
    if (simulateLoading) return 'Running simulation...'
    return ''
  }, [authLoading, uploadLoading, trainLoading, predictLoading, inventoryLoading, simulateLoading])

  useEffect(() => {
    setAuthToken(token)
    if (token) {
      localStorage.setItem('token', token)
    } else {
      localStorage.removeItem('token')
    }
  }, [token])

  const forecastChart = useMemo(() => {
    if (!forecast.length) return null
    return {
      labels: forecast.map((point) => point.day),
      datasets: [
        {
          label: 'Lower bound',
          data: forecast.map((point) => point.lower),
          borderColor: 'rgba(42, 127, 98, 0.2)',
          backgroundColor: 'rgba(42, 127, 98, 0.08)',
          fill: '+1',
          pointRadius: 0,
          tension: 0.35,
        },
        {
          label: 'Upper bound',
          data: forecast.map((point) => point.upper),
          borderColor: 'rgba(25, 50, 60, 0.25)',
          backgroundColor: 'rgba(25, 50, 60, 0.08)',
          fill: false,
          pointRadius: 0,
          tension: 0.35,
        },
        {
          label: 'Predicted units',
          data: forecast.map((point) => point.units),
          borderColor: '#ff6b35',
          backgroundColor: 'rgba(255, 107, 53, 0.2)',
          pointRadius: 0,
          borderWidth: 2,
          tension: 0.35,
        },
      ],
    }
  }, [forecast])

  const simulationChart = useMemo(() => {
    if (!simulation.length) return null
    return {
      labels: simulation.map((point) => `Day ${point.day}`),
      datasets: [
        {
          label: 'Stock on hand',
          data: simulation.map((point) => point.stock),
          borderColor: '#19323c',
          backgroundColor: 'rgba(25, 50, 60, 0.15)',
          pointRadius: 0,
          borderWidth: 2,
          tension: 0.25,
        },
      ],
    }
  }, [simulation])

  const chartOptions = useMemo<ChartOptions<'line'>>(
    () => ({
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: 'index' as const, intersect: false },
      plugins: {
        legend: { labels: { color: '#3b3532', usePointStyle: true, boxWidth: 8 } },
        tooltip: { backgroundColor: '#1c1a19' },
      },
      scales: {
        x: { grid: { color: 'rgba(25, 50, 60, 0.08)' }, ticks: { color: '#5a514b', maxTicksLimit: 8 } },
        y: { grid: { color: 'rgba(25, 50, 60, 0.08)' }, ticks: { color: '#5a514b' } },
      },
    }),
    [],
  )

  async function handleRegister() {
    setStatus('')
    setError('')
    setAuthLoading(true)
    try {
      await api.post('/register', { email, password })
      setStatus('Account created. You can login now.')
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Registration failed')
    } finally {
      setAuthLoading(false)
    }
  }

  async function handleLogin() {
    setStatus('')
    setError('')
    setAuthLoading(true)
    try {
      const response = await api.post('/login', { email, password })
      setToken(response.data.access_token)
      setStatus('Logged in. Token saved.')
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Login failed')
    } finally {
      setAuthLoading(false)
    }
  }

  async function handleUpload() {
    if (!uploadFile) return
    setUploadResult('')
    setError('')
    setUploadLoading(true)
    try {
      const formData = new FormData()
      formData.append('file', uploadFile)
      const response = await api.post('/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setUploadResult(JSON.stringify(response.data, null, 2))
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Upload failed')
    } finally {
      setUploadLoading(false)
    }
  }

  async function handleTrain() {
    setStatus('')
    setError('')
    setTrainLoading(true)
    try {
      const response = await api.post('/train', { product_id: productId })
      setStatus(`Model trained: MAE ${response.data.mae.toFixed(2)}`)
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Training failed')
    } finally {
      setTrainLoading(false)
    }
  }

  async function handlePredict() {
    setError('')
    setPredictLoading(true)
    try {
      const response = await api.post('/predict', {
        product_id: productId,
        horizon_days: horizonDays,
      })
      setForecast(response.data.forecasts)
      setForecastReason(response.data.reason)
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Prediction failed')
    } finally {
      setPredictLoading(false)
    }
  }

  async function handleInventoryUpdate() {
    setInventoryStatus('')
    setError('')
    setInventoryLoading(true)
    try {
      const response = await api.put(`/inventory/${inventoryProductId}`, {
        stock_on_hand: stockOnHand,
      })
      setInventoryStatus(`Saved ${response.data.stock_on_hand} units for ${response.data.product_id}`)
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Inventory update failed')
    } finally {
      setInventoryLoading(false)
    }
  }

  async function handleSimulate() {
    setError('')
    setSimulateLoading(true)
    try {
      const response = await api.post('/simulate', {
        product_id: productId,
        disruption_days: disruptionDays,
      })
      setSimulation(response.data.chart_data)
      setStockoutDay(response.data.stockout_day)
      setRevenueLost(response.data.revenue_lost)
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Simulation failed')
    } finally {
      setSimulateLoading(false)
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <div className="badge">DemandCast</div>
          <h1 className="brand-title">Pitch Console</h1>
          <p className="brand-subtitle">Tell the story in one clean flow.</p>
        </div>

        <nav className="nav">
          <button
            className={`nav-item ${activeTab === 'auth' ? 'active' : ''}`}
            onClick={() => setActiveTab('auth')}
          >
            Auth
          </button>
          <button
            className={`nav-item ${activeTab === 'overview' ? 'active' : ''}`}
            onClick={() => setActiveTab('overview')}
          >
            Overview
          </button>
          <button
            className={`nav-item ${activeTab === 'upload' ? 'active' : ''}`}
            onClick={() => setActiveTab('upload')}
          >
            Upload
          </button>
          <button
            className={`nav-item ${activeTab === 'forecast' ? 'active' : ''}`}
            onClick={() => setActiveTab('forecast')}
          >
            Forecast
          </button>
          <button
            className={`nav-item ${activeTab === 'inventory' ? 'active' : ''}`}
            onClick={() => setActiveTab('inventory')}
          >
            Inventory
          </button>
          <button
            className={`nav-item ${activeTab === 'simulation' ? 'active' : ''}`}
            onClick={() => setActiveTab('simulation')}
          >
            Simulation
          </button>
        </nav>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <span className="badge">Pitch Mode</span>
            <h2>Demand Forecasting Console</h2>
            <p>Show the model output and business impact in a single screen.</p>
          </div>
          <div className="stats">
            <div className="stat">
              <span>Product</span>
              <strong>{productId}</strong>
            </div>
            <div className="stat">
              <span>Stockout day</span>
              <strong>{stockoutDay ?? '—'}</strong>
            </div>
            <div className="stat">
              <span>Revenue lost</span>
              <strong>{revenueLost ? revenueLost.toFixed(2) : '—'}</strong>
            </div>
          </div>
        </header>

        {(status || error) && <div className={error ? 'status error' : 'status'}>{error || status}</div>}

        <section className="content">
          {activeTab === 'auth' && (
            <div className="layout">
              <div className="card">
                <h2>Account Access</h2>
                {(status || error) && <div className={error ? 'status error' : 'status'}>{error || status}</div>}
                <div className="field">
                  <label>Email</label>
                  <input
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    placeholder="you@store.com"
                    autoComplete="email"
                  />
                </div>
                <div className="field">
                  <label>Password</label>
                  <input
                    type="password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    placeholder="••••••••"
                    autoComplete="current-password"
                  />
                </div>
                <div className="split">
                  <button className="secondary" onClick={handleRegister} disabled={authLoading}>
                    Register
                  </button>
                  <button onClick={handleLogin} disabled={authLoading}>
                    Login
                  </button>
                </div>
                <div className="footer-note">Token stored locally once you login.</div>
              </div>

              <div className="card">
                <h2>Before you begin</h2>
                <div className="footer-note">
                  Use the Upload tab to provide sales history, then Train & Forecast to generate predictions.
                </div>
                <div className="footer-note">
                  Forecasting, inventory, and simulation actions require a login token.
                </div>
                {hasToken && <div className="status">Token detected. You are signed in.</div>}
              </div>
            </div>
          )}

          {activeTab === 'overview' && (
            <div className="layout">
              <div className="card chart-card">
                <h2 className="section-title">30-Day Demand Forecast</h2>
                {forecastChart ? (
                  <div className="chart-frame">
                    <Line data={forecastChart} options={chartOptions} />
                  </div>
                ) : (
                  <div className="footer-note">Run predict to see the forecast curve.</div>
                )}
                {forecastReason && <div className="footer-note">{forecastReason}</div>}
              </div>
              <div className="card chart-card">
                <h2 className="section-title">Stockout Simulation</h2>
                {simulationChart ? (
                  <div className="chart-frame">
                    <Line data={simulationChart} options={chartOptions} />
                  </div>
                ) : (
                  <div className="footer-note">Run a simulation to see stock trajectory.</div>
                )}
              </div>
            </div>
          )}

          {activeTab === 'upload' && (
            <div className="card">
              <h2>Upload Sales CSV</h2>
              <div className="field">
                <label>CSV File</label>
                <input type="file" accept=".csv" onChange={(event) => setUploadFile(event.target.files?.[0] ?? null)} />
              </div>
              <button onClick={handleUpload} disabled={uploadLoading}>
                Upload
              </button>
              {uploadResult && <pre className="footer-note">{uploadResult}</pre>}
            </div>
          )}

          {activeTab === 'forecast' && (
            <div className="card">
              <h2>Train & Forecast</h2>
              <div className="field">
                <label>Product ID</label>
                <input value={productId} onChange={(event) => setProductId(event.target.value)} />
              </div>
              <div className="field">
                <label>Forecast Horizon (days)</label>
                <input
                  type="number"
                  min={1}
                  max={365}
                  value={horizonDays}
                  onChange={(event) => setHorizonDays(Number(event.target.value))}
                />
              </div>
              <div className="split">
                <button className="secondary" onClick={handleTrain} disabled={!hasToken || trainLoading}>
                  Train
                </button>
                <button onClick={handlePredict} disabled={!hasToken || predictLoading}>
                  Predict
                </button>
              </div>
              {!hasToken && <div className="footer-note">Login to run train/predict.</div>}
              {forecastReason && <div className="footer-note">{forecastReason}</div>}
            </div>
          )}

          {activeTab === 'inventory' && (
            <div className="card">
              <h2>Inventory</h2>
              <div className="field">
                <label>Product ID</label>
                <input
                  value={inventoryProductId}
                  onChange={(event) => setInventoryProductId(event.target.value)}
                />
              </div>
              <div className="field">
                <label>Stock on hand</label>
                <input
                  type="number"
                  min={0}
                  value={stockOnHand}
                  onChange={(event) => setStockOnHand(Number(event.target.value))}
                />
              </div>
              <button onClick={handleInventoryUpdate} disabled={!hasToken || inventoryLoading}>
                Save Inventory
              </button>
              {inventoryStatus && <div className="status">{inventoryStatus}</div>}
            </div>
          )}

          {activeTab === 'simulation' && (
            <div className="card">
              <h2>Disruption Simulation</h2>
              <div className="field">
                <label>Disruption days</label>
                <input
                  type="number"
                  min={0}
                  max={60}
                  value={disruptionDays}
                  onChange={(event) => setDisruptionDays(Number(event.target.value))}
                />
              </div>
              <button onClick={handleSimulate} disabled={!hasToken || simulateLoading}>
                Simulate
              </button>
            </div>
          )}
        </section>

        {isBusy && (
          <div className="loading-overlay">
            <div className="spinner" />
            <div>{loadingLabel}</div>
          </div>
        )}
      </main>
    </div>
  )
}
