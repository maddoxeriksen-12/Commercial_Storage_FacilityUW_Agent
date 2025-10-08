import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  Box,
  Container,
  Typography,
  Grid,
  Card,
  CardContent,
  Paper,
  Chip,
  Divider,
  CircularProgress,
  Alert,
  Tab,
  Tabs,
} from '@mui/material';
import {
  TrendingUp,
  AttachMoney,
  Assessment,
  Home,
  LocationOn,
  ShowChart,
} from '@mui/icons-material';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Area,
  AreaChart,
} from 'recharts';
import { motion } from 'framer-motion';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

interface DashboardData {
  kpis: {
    purchase_price: number;
    current_gpi: number;
    pro_forma_gpi: number;
    irr: number;
    cap_rate_stabilized: number;
    cash_on_cash: number;
  };
  tax_analysis: any;
  competitor_analysis: any;
  charts: {
    revenue_projection: any;
    occupancy_ramp: any;
    cash_flow: any;
  };
  facility_info: any;
  assumptions: any;
}

const COLORS = ['#007AFF', '#5856D6', '#34C759', '#FF9500', '#FF3B30'];

const DashboardPage: React.FC = () => {
  const { jobId } = useParams<{ jobId: string }>();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tabValue, setTabValue] = useState(0);

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const response = await axios.get(`${API_URL}/api/dashboard/${jobId}`);
        setData(response.data);
        setLoading(false);
      } catch (err) {
        console.error('Error fetching dashboard:', err);
        setError('Failed to load dashboard data');
        setLoading(false);
      }
    };

    if (jobId) {
      fetchDashboard();
    }
  }, [jobId]);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(value);
  };

  const formatPercent = (value: number) => {
    return `${(value * 100).toFixed(1)}%`;
  };

  if (loading) {
    return (
      <Box
        sx={{
          minHeight: '100vh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <CircularProgress />
      </Box>
    );
  }

  if (error || !data) {
    return (
      <Box
        sx={{
          minHeight: '100vh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <Alert severity="error">{error || 'No data available'}</Alert>
      </Box>
    );
  }

  return (
    <Box sx={{ minHeight: '100vh', backgroundColor: '#F2F2F7', pb: 4 }}>
      {/* Header */}
      <Box
        sx={{
          background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
          color: 'white',
          pt: 4,
          pb: 6,
        }}
      >
        <Container maxWidth="xl">
          <Typography variant="h3" fontWeight={700} gutterBottom>
            {data.facility_info.name}
          </Typography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mt: 2 }}>
            <Chip
              icon={<LocationOn />}
              label={`${data.facility_info.address}, ${data.facility_info.city_zip}`}
              sx={{ backgroundColor: 'rgba(255,255,255,0.2)', color: 'white' }}
            />
          </Box>
        </Container>
      </Box>

      <Container maxWidth="xl" sx={{ mt: -4 }}>
        {/* KPI Cards */}
        <Grid container spacing={3} sx={{ mb: 4 }}>
          <Grid item xs={12} sm={6} md={4} lg={2}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <AttachMoney sx={{ color: 'primary.main', mr: 1 }} />
                    <Typography variant="body2" color="text.secondary">
                      Purchase Price
                    </Typography>
                  </Box>
                  <Typography variant="h5" fontWeight={600}>
                    {formatCurrency(data.kpis.purchase_price)}
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>

          <Grid item xs={12} sm={6} md={4} lg={2}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <TrendingUp sx={{ color: 'success.main', mr: 1 }} />
                    <Typography variant="body2" color="text.secondary">
                      Current GPI
                    </Typography>
                  </Box>
                  <Typography variant="h5" fontWeight={600}>
                    {formatCurrency(data.kpis.current_gpi)}
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>

          <Grid item xs={12} sm={6} md={4} lg={2}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <ShowChart sx={{ color: 'info.main', mr: 1 }} />
                    <Typography variant="body2" color="text.secondary">
                      Pro Forma GPI
                    </Typography>
                  </Box>
                  <Typography variant="h5" fontWeight={600}>
                    {formatCurrency(data.kpis.pro_forma_gpi)}
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>

          <Grid item xs={12} sm={6} md={4} lg={2}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <Assessment sx={{ color: 'secondary.main', mr: 1 }} />
                    <Typography variant="body2" color="text.secondary">
                      IRR
                    </Typography>
                  </Box>
                  <Typography variant="h5" fontWeight={600}>
                    {formatPercent(data.kpis.irr)}
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>

          <Grid item xs={12} sm={6} md={4} lg={2}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <Home sx={{ color: 'warning.main', mr: 1 }} />
                    <Typography variant="body2" color="text.secondary">
                      Cap Rate
                    </Typography>
                  </Box>
                  <Typography variant="h5" fontWeight={600}>
                    {formatPercent(data.kpis.cap_rate_stabilized)}
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>

          <Grid item xs={12} sm={6} md={4} lg={2}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.6 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <AttachMoney sx={{ color: 'error.main', mr: 1 }} />
                    <Typography variant="body2" color="text.secondary">
                      Cash on Cash
                    </Typography>
                  </Box>
                  <Typography variant="h5" fontWeight={600}>
                    {formatPercent(data.kpis.cash_on_cash)}
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>
        </Grid>

        {/* Tabs */}
        <Paper sx={{ mb: 3, borderRadius: 3 }}>
          <Tabs value={tabValue} onChange={handleTabChange} sx={{ px: 2 }}>
            <Tab label="Financial Projections" />
            <Tab label="Market Analysis" />
            <Tab label="Tax Analysis" />
            <Tab label="Assumptions" />
          </Tabs>
        </Paper>

        {/* Tab Content */}
        {tabValue === 0 && (
          <Grid container spacing={3}>
            {/* Revenue Projection Chart */}
            <Grid item xs={12} lg={6}>
              <Card sx={{ borderRadius: 3, height: 400 }}>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Revenue Projection
                  </Typography>
                  <ResponsiveContainer width="100%" height={320}>
                    <AreaChart data={data.charts.revenue_projection.datasets[0].data.map(
                      (value: number, index: number) => ({
                        year: data.charts.revenue_projection.labels[index],
                        revenue: value,
                      })
                    )}>
                      <defs>
                        <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#007AFF" stopOpacity={0.8} />
                          <stop offset="95%" stopColor="#007AFF" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="year" />
                      <YAxis tickFormatter={(value) => `$${(value / 1000000).toFixed(1)}M`} />
                      <Tooltip formatter={(value: any) => formatCurrency(value)} />
                      <Area
                        type="monotone"
                        dataKey="revenue"
                        stroke="#007AFF"
                        fill="url(#colorRevenue)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </Grid>

            {/* Occupancy Ramp Chart */}
            <Grid item xs={12} lg={6}>
              <Card sx={{ borderRadius: 3, height: 400 }}>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Occupancy Ramp
                  </Typography>
                  <ResponsiveContainer width="100%" height={320}>
                    <LineChart data={data.charts.occupancy_ramp.datasets[0].data.map(
                      (value: number, index: number) => ({
                        month: data.charts.occupancy_ramp.labels[index],
                        occupancy: value,
                      })
                    )}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="month" />
                      <YAxis tickFormatter={(value) => `${value}%`} />
                      <Tooltip formatter={(value: any) => `${value}%`} />
                      <Line
                        type="monotone"
                        dataKey="occupancy"
                        stroke="#34C759"
                        strokeWidth={3}
                        dot={{ fill: '#34C759' }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </Grid>

            {/* Cash Flow Chart */}
            <Grid item xs={12}>
              <Card sx={{ borderRadius: 3 }}>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Net Cash Flow Projection
                  </Typography>
                  <ResponsiveContainer width="100%" height={320}>
                    <BarChart data={data.charts.cash_flow.datasets[0].data.map(
                      (value: number, index: number) => ({
                        year: data.charts.cash_flow.labels[index],
                        cashFlow: value,
                      })
                    )}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="year" />
                      <YAxis tickFormatter={(value) => `$${(value / 1000).toFixed(0)}K`} />
                      <Tooltip formatter={(value: any) => formatCurrency(value)} />
                      <Bar dataKey="cashFlow" fill="#5856D6" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        )}

        {tabValue === 1 && (
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Card sx={{ borderRadius: 3 }}>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Competitor Analysis
                  </Typography>
                  <Grid container spacing={2} sx={{ mt: 2 }}>
                    <Grid item xs={12} md={4}>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Total Competitors Found
                      </Typography>
                      <Typography variant="h4">
                        {data.competitor_analysis.total_competitors_found || 0}
                      </Typography>
                    </Grid>
                    <Grid item xs={12} md={4}>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Competitors Used in Analysis
                      </Typography>
                      <Typography variant="h4">
                        {data.competitor_analysis.competitors_used || 0}
                      </Typography>
                    </Grid>
                    <Grid item xs={12} md={4}>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Search Radius
                      </Typography>
                      <Typography variant="h4">
                        {data.competitor_analysis.search_radius || 0} miles
                      </Typography>
                    </Grid>
                  </Grid>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        )}

        {tabValue === 2 && (
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Card sx={{ borderRadius: 3 }}>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Tax Analysis Summary
                  </Typography>
                  <Grid container spacing={2} sx={{ mt: 2 }}>
                    <Grid item xs={12} md={3}>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Parcels Analyzed
                      </Typography>
                      <Typography variant="h4">
                        {data.tax_analysis.parcels_scraped || 0}
                      </Typography>
                    </Grid>
                    <Grid item xs={12} md={3}>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Total Market Value
                      </Typography>
                      <Typography variant="h5">
                        {formatCurrency(data.tax_analysis.total_market_value || 0)}
                      </Typography>
                    </Grid>
                    <Grid item xs={12} md={3}>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Total Assessed Value
                      </Typography>
                      <Typography variant="h5">
                        {formatCurrency(data.tax_analysis.total_assessed_value || 0)}
                      </Typography>
                    </Grid>
                    <Grid item xs={12} md={3}>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Annual Taxes
                      </Typography>
                      <Typography variant="h5">
                        {formatCurrency(data.tax_analysis.total_taxes || 0)}
                      </Typography>
                    </Grid>
                  </Grid>
                  <Divider sx={{ my: 3 }} />
                  <Chip
                    label={`Tax Calculation: ${data.tax_analysis.tax_used === 'new' ? 'New (Reassessed)' : 'Current'}`}
                    color={data.tax_analysis.tax_used === 'new' ? 'warning' : 'info'}
                  />
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        )}

        {tabValue === 3 && (
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Card sx={{ borderRadius: 3 }}>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Investment Assumptions
                  </Typography>
                  <Grid container spacing={3} sx={{ mt: 1 }}>
                    <Grid item xs={12} md={6}>
                      <Typography variant="subtitle1" gutterBottom fontWeight={600}>
                        Growth Assumptions
                      </Typography>
                      <Box sx={{ pl: 2 }}>
                        <Typography variant="body2" color="text.secondary">
                          Revenue/Expense Escalator: {formatPercent(data.assumptions.revenue_expense_escalator)}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Exit Cap Rate: {formatPercent(data.assumptions.exit_cap_rate)}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Months to Stabilization: {data.assumptions.months_to_stabilization}
                        </Typography>
                      </Box>
                    </Grid>
                    <Grid item xs={12} md={6}>
                      <Typography variant="subtitle1" gutterBottom fontWeight={600}>
                        Debt Parameters
                      </Typography>
                      <Box sx={{ pl: 2 }}>
                        <Typography variant="body2" color="text.secondary">
                          LTV: {(data.kpis.purchase_price * 0.7 / data.kpis.purchase_price * 100).toFixed(0)}%
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Interest Rate: 5.5%
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Amortization: 30 years
                        </Typography>
                      </Box>
                    </Grid>
                  </Grid>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        )}
      </Container>
    </Box>
  );
};

export default DashboardPage;