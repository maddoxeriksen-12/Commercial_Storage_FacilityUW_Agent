import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Container,
  Typography,
  Card,
  CardContent,
  CircularProgress,
  Button,
  Stepper,
  Step,
  StepLabel,
  Alert,
  LinearProgress,
  Chip,
  Grid,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
} from '@mui/material';
import {
  CheckCircle,
  Error,
  Info,
  Download,
  Dashboard,
  Description,
  Search,
  Calculate,
  Storage,
} from '@mui/icons-material';
import { motion } from 'framer-motion';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

interface AnalysisStatus {
  job_id: string;
  status: string;
  progress: number;
  current_step: string | null;
  results: any | null;
  error: string | null;
  created_at: string;
  completed_at: string | null;
}

const analysisSteps = [
  { label: 'Initializing', icon: <Info /> },
  { label: 'Scraping Tax Data', icon: <Search /> },
  { label: 'Finding Competitors', icon: <Storage /> },
  { label: 'Analyzing Rates', icon: <Calculate /> },
  { label: 'Generating Model', icon: <Description /> },
];

const AnalysisPage: React.FC = () => {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const [status, setStatus] = useState<AnalysisStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) return;

    const fetchStatus = async () => {
      try {
        const response = await axios.get(`${API_URL}/api/status/${jobId}`);
        setStatus(response.data);
        setLoading(false);

        // If analysis is complete, stop polling
        if (response.data.status === 'complete' || response.data.status === 'failed') {
          return true;
        }
        return false;
      } catch (err) {
        console.error('Error fetching status:', err);
        setError('Failed to fetch analysis status');
        setLoading(false);
        return true;
      }
    };

    // Initial fetch
    fetchStatus();

    // Poll for updates
    const interval = setInterval(async () => {
      const shouldStop = await fetchStatus();
      if (shouldStop) {
        clearInterval(interval);
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [jobId]);

  const handleDownloadExcel = async () => {
    window.open(`${API_URL}/api/download/${jobId}/excel`, '_blank');
  };

  const handleDownloadPDF = async () => {
    window.open(`${API_URL}/api/download/${jobId}/pdf`, '_blank');
  };

  const handleViewDashboard = () => {
    navigate(`/dashboard/${jobId}`);
  };

  const getActiveStep = () => {
    if (!status) return 0;
    const stepIndex = analysisSteps.findIndex((step) =>
      status.current_step?.toLowerCase().includes(step.label.toLowerCase())
    );
    return stepIndex >= 0 ? stepIndex : Math.floor((status.progress / 100) * analysisSteps.length);
  };

  if (loading && !status) {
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

  if (error) {
    return (
      <Box
        sx={{
          minHeight: '100vh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <Alert severity="error">{error}</Alert>
      </Box>
    );
  }

  return (
    <Box
      sx={{
        minHeight: '100vh',
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        paddingTop: 8,
        paddingBottom: 8,
      }}
    >
      <Container maxWidth="lg">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <Card sx={{ borderRadius: 4 }}>
            <CardContent sx={{ p: 4 }}>
              {/* Header */}
              <Box sx={{ mb: 4 }}>
                <Typography variant="h4" gutterBottom fontWeight={600}>
                  Analysis Progress
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mt: 2 }}>
                  <Chip
                    label={`Job ID: ${jobId?.substring(0, 8)}...`}
                    variant="outlined"
                  />
                  <Chip
                    label={status?.status || 'Unknown'}
                    color={
                      status?.status === 'complete'
                        ? 'success'
                        : status?.status === 'failed'
                        ? 'error'
                        : 'info'
                    }
                  />
                </Box>
              </Box>

              {/* Progress Bar */}
              <Box sx={{ mb: 4 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2" color="text.secondary">
                    {status?.current_step || 'Processing...'}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {Math.round(status?.progress || 0)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={status?.progress || 0}
                  sx={{ height: 8, borderRadius: 4 }}
                />
              </Box>

              {/* Stepper */}
              <Stepper activeStep={getActiveStep()} sx={{ mb: 4 }}>
                {analysisSteps.map((step, index) => (
                  <Step key={index}>
                    <StepLabel>{step.label}</StepLabel>
                  </Step>
                ))}
              </Stepper>

              {/* Status-specific content */}
              {status?.status === 'complete' && (
                <motion.div
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.3 }}
                >
                  <Alert severity="success" sx={{ mb: 3 }}>
                    <Typography variant="h6" gutterBottom>
                      Analysis Complete!
                    </Typography>
                    <Typography variant="body2">
                      Your underwriting analysis has been completed successfully. You can now
                      download the Excel model or view the interactive dashboard.
                    </Typography>
                  </Alert>

                  {/* Results Summary */}
                  {status.results?.summary && (
                    <Card sx={{ mb: 3, backgroundColor: 'grey.50' }}>
                      <CardContent>
                        <Typography variant="h6" gutterBottom>
                          Key Metrics
                        </Typography>
                        <Grid container spacing={2}>
                          <Grid item xs={6} md={3}>
                            <Typography variant="body2" color="text.secondary">
                              Current GPI
                            </Typography>
                            <Typography variant="h6">
                              ${status.results.summary.current_gpi?.toLocaleString() || 'N/A'}
                            </Typography>
                          </Grid>
                          <Grid item xs={6} md={3}>
                            <Typography variant="body2" color="text.secondary">
                              Pro Forma GPI
                            </Typography>
                            <Typography variant="h6">
                              ${status.results.summary.pro_forma_gpi?.toLocaleString() || 'N/A'}
                            </Typography>
                          </Grid>
                          <Grid item xs={6} md={3}>
                            <Typography variant="body2" color="text.secondary">
                              IRR
                            </Typography>
                            <Typography variant="h6">
                              {((status.results.summary.irr || 0) * 100).toFixed(1)}%
                            </Typography>
                          </Grid>
                          <Grid item xs={6} md={3}>
                            <Typography variant="body2" color="text.secondary">
                              Cap Rate
                            </Typography>
                            <Typography variant="h6">
                              {((status.results.summary.cap_rate_stabilized || 0) * 100).toFixed(1)}%
                            </Typography>
                          </Grid>
                        </Grid>
                      </CardContent>
                    </Card>
                  )}

                  {/* Action Buttons */}
                  <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
                    <Button
                      variant="contained"
                      startIcon={<Dashboard />}
                      onClick={handleViewDashboard}
                      size="large"
                    >
                      View Dashboard
                    </Button>
                    <Button
                      variant="outlined"
                      startIcon={<Download />}
                      onClick={handleDownloadExcel}
                      size="large"
                    >
                      Download Excel Model
                    </Button>
                    <Button
                      variant="outlined"
                      startIcon={<Description />}
                      onClick={handleDownloadPDF}
                      size="large"
                    >
                      Download PDF Report
                    </Button>
                  </Box>
                </motion.div>
              )}

              {status?.status === 'failed' && (
                <Alert severity="error" sx={{ mb: 3 }}>
                  <Typography variant="h6" gutterBottom>
                    Analysis Failed
                  </Typography>
                  <Typography variant="body2">
                    {status.error || 'An unknown error occurred during the analysis.'}
                  </Typography>
                </Alert>
              )}

              {status?.status === 'running' && (
                <Box sx={{ textAlign: 'center', py: 4 }}>
                  <CircularProgress size={60} />
                  <Typography variant="body1" sx={{ mt: 2 }}>
                    Analysis in progress...
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                    This may take a few minutes depending on the complexity of the analysis.
                  </Typography>
                </Box>
              )}

              {/* Analysis Details */}
              {status?.results?.steps && (
                <Box sx={{ mt: 4 }}>
                  <Typography variant="h6" gutterBottom>
                    Analysis Steps Completed
                  </Typography>
                  <List>
                    {status.results.steps.map((step: any, index: number) => (
                      <ListItem key={index}>
                        <ListItemIcon>
                          <CheckCircle color="success" />
                        </ListItemIcon>
                        <ListItemText
                          primary={step.step}
                          secondary={`Status: ${step.status}`}
                        />
                      </ListItem>
                    ))}
                  </List>
                </Box>
              )}
            </CardContent>
          </Card>
        </motion.div>
      </Container>
    </Box>
  );
};

export default AnalysisPage;