import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Container,
  Typography,
  TextField,
  Button,
  Card,
  CardContent,
  Grid,
  Stepper,
  Step,
  StepLabel,
  StepContent,
  Chip,
  IconButton,
  InputAdornment,
  Collapse,
  Alert,
  LinearProgress,
} from '@mui/material';
import {
  Business,
  LocationOn,
  AttachMoney,
  Add,
  Delete,
  CloudUpload,
  Analytics,
  TrendingUp,
  Assessment,
} from '@mui/icons-material';
import { motion } from 'framer-motion';
import { useDropzone } from 'react-dropzone';
import toast from 'react-hot-toast';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const steps = [
  'Facility Information',
  'Financial Details',
  'Investment Parameters',
  'Upload Documents',
];

interface FormData {
  // Facility Info
  facilityName: string;
  address: string;
  cityZip: string;
  parcelIds: string[];
  dealSource: string;

  // Financial Details
  purchasePrice: number;
  capex: number;
  closingCosts: number;

  // Investment Parameters
  revenueExpenseEscalator: number;
  exitCapRate: number;
  monthsToStabilization: number;
  ltv: number;
  interestRate: number;
  amortizationYears: number;
  interestOnlyMonths: number;

  // Comp Search
  searchRadiusMiles: number;
  maxComps: number;
  reassessmentOnPurchase: boolean;
}

const HomePage: React.FC = () => {
  const navigate = useNavigate();
  const [activeStep, setActiveStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [pnlFile, setPnlFile] = useState<File | null>(null);

  const [formData, setFormData] = useState<FormData>({
    facilityName: '',
    address: '',
    cityZip: '',
    parcelIds: [''],
    dealSource: 'Direct',
    purchasePrice: 0,
    capex: 0,
    closingCosts: 0,
    revenueExpenseEscalator: 3,
    exitCapRate: 7.25,
    monthsToStabilization: 18,
    ltv: 70,
    interestRate: 5.5,
    amortizationYears: 30,
    interestOnlyMonths: 0,
    searchRadiusMiles: 15,
    maxComps: 10,
    reassessmentOnPurchase: true,
  });

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop: (acceptedFiles) => {
      if (acceptedFiles.length > 0) {
        setPnlFile(acceptedFiles[0]);
        toast.success(`P&L file "${acceptedFiles[0].name}" uploaded`);
      }
    },
    accept: {
      'text/csv': ['.csv'],
      'application/pdf': ['.pdf'],
    },
    multiple: false,
  });

  const handleNext = () => {
    setActiveStep((prevStep) => prevStep + 1);
  };

  const handleBack = () => {
    setActiveStep((prevStep) => prevStep - 1);
  };

  const handleAddParcelId = () => {
    setFormData({
      ...formData,
      parcelIds: [...formData.parcelIds, ''],
    });
  };

  const handleRemoveParcelId = (index: number) => {
    const newParcelIds = formData.parcelIds.filter((_, i) => i !== index);
    setFormData({
      ...formData,
      parcelIds: newParcelIds,
    });
  };

  const handleParcelIdChange = (index: number, value: string) => {
    const newParcelIds = [...formData.parcelIds];
    newParcelIds[index] = value;
    setFormData({
      ...formData,
      parcelIds: newParcelIds,
    });
  };

  const handleSubmit = async () => {
    setLoading(true);

    try {
      // Start the analysis
      const response = await axios.post(`${API_URL}/api/analyze`, {
        facility_name: formData.facilityName,
        address: formData.address,
        city_zip: formData.cityZip,
        parcel_ids: formData.parcelIds.filter((id) => id.trim() !== ''),
        purchase_price: formData.purchasePrice,
        capex: formData.capex,
        closing_costs: formData.closingCosts,
        deal_source: formData.dealSource,
        revenue_expense_escalator: formData.revenueExpenseEscalator / 100,
        exit_cap_rate: formData.exitCapRate / 100,
        months_to_stabilization: formData.monthsToStabilization,
        ltv: formData.ltv / 100,
        interest_rate: formData.interestRate / 100,
        amortization_years: formData.amortizationYears,
        interest_only_months: formData.interestOnlyMonths,
        search_radius_miles: formData.searchRadiusMiles,
        max_comps: formData.maxComps,
        reassessment_on_purchase: formData.reassessmentOnPurchase,
      });

      const jobId = response.data.job_id;

      // Upload P&L if provided
      if (pnlFile) {
        const formData = new FormData();
        formData.append('file', pnlFile);
        await axios.post(`${API_URL}/api/upload/pnl?job_id=${jobId}`, formData);
      }

      toast.success('Analysis started successfully!');
      navigate(`/analysis/${jobId}`);
    } catch (error) {
      console.error('Error starting analysis:', error);
      toast.error('Failed to start analysis. Please try again.');
    } finally {
      setLoading(false);
    }
  };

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
          <Card sx={{ borderRadius: 4, overflow: 'visible' }}>
            <CardContent sx={{ p: 4 }}>
              {/* Header */}
              <Box sx={{ mb: 4, textAlign: 'center' }}>
                <Typography variant="h3" gutterBottom fontWeight={700}>
                  Storage Facility Underwriting
                </Typography>
                <Typography variant="body1" color="text.secondary">
                  AI-powered analysis for smarter investment decisions
                </Typography>
              </Box>

              {/* Progress Bar */}
              {loading && <LinearProgress sx={{ mb: 2 }} />}

              {/* Stepper */}
              <Stepper activeStep={activeStep} orientation="vertical">
                {/* Step 1: Facility Information */}
                <Step>
                  <StepLabel>
                    <Typography variant="h6">Facility Information</Typography>
                  </StepLabel>
                  <StepContent>
                    <Grid container spacing={3}>
                      <Grid item xs={12}>
                        <TextField
                          fullWidth
                          label="Facility Name"
                          value={formData.facilityName}
                          onChange={(e) =>
                            setFormData({ ...formData, facilityName: e.target.value })
                          }
                          InputProps={{
                            startAdornment: (
                              <InputAdornment position="start">
                                <Business />
                              </InputAdornment>
                            ),
                          }}
                        />
                      </Grid>
                      <Grid item xs={12} md={6}>
                        <TextField
                          fullWidth
                          label="Address"
                          value={formData.address}
                          onChange={(e) =>
                            setFormData({ ...formData, address: e.target.value })
                          }
                          InputProps={{
                            startAdornment: (
                              <InputAdornment position="start">
                                <LocationOn />
                              </InputAdornment>
                            ),
                          }}
                        />
                      </Grid>
                      <Grid item xs={12} md={6}>
                        <TextField
                          fullWidth
                          label="City, State ZIP"
                          value={formData.cityZip}
                          onChange={(e) =>
                            setFormData({ ...formData, cityZip: e.target.value })
                          }
                        />
                      </Grid>
                      <Grid item xs={12}>
                        <Typography variant="subtitle1" gutterBottom>
                          Parcel IDs
                        </Typography>
                        {formData.parcelIds.map((parcelId, index) => (
                          <Box key={index} sx={{ display: 'flex', mb: 1 }}>
                            <TextField
                              fullWidth
                              size="small"
                              placeholder="Enter parcel ID"
                              value={parcelId}
                              onChange={(e) =>
                                handleParcelIdChange(index, e.target.value)
                              }
                            />
                            <IconButton
                              onClick={() => handleRemoveParcelId(index)}
                              disabled={formData.parcelIds.length === 1}
                              sx={{ ml: 1 }}
                            >
                              <Delete />
                            </IconButton>
                          </Box>
                        ))}
                        <Button
                          startIcon={<Add />}
                          onClick={handleAddParcelId}
                          size="small"
                        >
                          Add Parcel ID
                        </Button>
                      </Grid>
                      <Grid item xs={12}>
                        <Box sx={{ mt: 2 }}>
                          <Button onClick={handleNext} variant="contained">
                            Continue
                          </Button>
                        </Box>
                      </Grid>
                    </Grid>
                  </StepContent>
                </Step>

                {/* Step 2: Financial Details */}
                <Step>
                  <StepLabel>
                    <Typography variant="h6">Financial Details</Typography>
                  </StepLabel>
                  <StepContent>
                    <Grid container spacing={3}>
                      <Grid item xs={12} md={4}>
                        <TextField
                          fullWidth
                          label="Purchase Price"
                          type="number"
                          value={formData.purchasePrice}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              purchasePrice: parseFloat(e.target.value) || 0,
                            })
                          }
                          InputProps={{
                            startAdornment: (
                              <InputAdornment position="start">$</InputAdornment>
                            ),
                          }}
                        />
                      </Grid>
                      <Grid item xs={12} md={4}>
                        <TextField
                          fullWidth
                          label="CapEx"
                          type="number"
                          value={formData.capex}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              capex: parseFloat(e.target.value) || 0,
                            })
                          }
                          InputProps={{
                            startAdornment: (
                              <InputAdornment position="start">$</InputAdornment>
                            ),
                          }}
                        />
                      </Grid>
                      <Grid item xs={12} md={4}>
                        <TextField
                          fullWidth
                          label="Closing Costs"
                          type="number"
                          value={formData.closingCosts}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              closingCosts: parseFloat(e.target.value) || 0,
                            })
                          }
                          InputProps={{
                            startAdornment: (
                              <InputAdornment position="start">$</InputAdornment>
                            ),
                          }}
                        />
                      </Grid>
                      <Grid item xs={12}>
                        <Box sx={{ mt: 2 }}>
                          <Button onClick={handleBack} sx={{ mr: 1 }}>
                            Back
                          </Button>
                          <Button onClick={handleNext} variant="contained">
                            Continue
                          </Button>
                        </Box>
                      </Grid>
                    </Grid>
                  </StepContent>
                </Step>

                {/* Step 3: Investment Parameters */}
                <Step>
                  <StepLabel>
                    <Typography variant="h6">Investment Parameters</Typography>
                  </StepLabel>
                  <StepContent>
                    <Grid container spacing={3}>
                      <Grid item xs={12} md={6}>
                        <Typography variant="subtitle2" gutterBottom>
                          Growth Assumptions
                        </Typography>
                        <TextField
                          fullWidth
                          label="Revenue/Expense Escalator"
                          type="number"
                          value={formData.revenueExpenseEscalator}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              revenueExpenseEscalator: parseFloat(e.target.value) || 0,
                            })
                          }
                          InputProps={{
                            endAdornment: (
                              <InputAdornment position="end">%</InputAdornment>
                            ),
                          }}
                          sx={{ mb: 2 }}
                        />
                        <TextField
                          fullWidth
                          label="Exit Cap Rate"
                          type="number"
                          value={formData.exitCapRate}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              exitCapRate: parseFloat(e.target.value) || 0,
                            })
                          }
                          InputProps={{
                            endAdornment: (
                              <InputAdornment position="end">%</InputAdornment>
                            ),
                          }}
                          sx={{ mb: 2 }}
                        />
                        <TextField
                          fullWidth
                          label="Months to Stabilization"
                          type="number"
                          value={formData.monthsToStabilization}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              monthsToStabilization: parseInt(e.target.value) || 0,
                            })
                          }
                        />
                      </Grid>
                      <Grid item xs={12} md={6}>
                        <Typography variant="subtitle2" gutterBottom>
                          Debt Parameters
                        </Typography>
                        <TextField
                          fullWidth
                          label="LTV"
                          type="number"
                          value={formData.ltv}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              ltv: parseFloat(e.target.value) || 0,
                            })
                          }
                          InputProps={{
                            endAdornment: (
                              <InputAdornment position="end">%</InputAdornment>
                            ),
                          }}
                          sx={{ mb: 2 }}
                        />
                        <TextField
                          fullWidth
                          label="Interest Rate"
                          type="number"
                          value={formData.interestRate}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              interestRate: parseFloat(e.target.value) || 0,
                            })
                          }
                          InputProps={{
                            endAdornment: (
                              <InputAdornment position="end">%</InputAdornment>
                            ),
                          }}
                          sx={{ mb: 2 }}
                        />
                        <TextField
                          fullWidth
                          label="Amortization Years"
                          type="number"
                          value={formData.amortizationYears}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              amortizationYears: parseInt(e.target.value) || 0,
                            })
                          }
                        />
                      </Grid>
                      <Grid item xs={12}>
                        <Box sx={{ mt: 2 }}>
                          <Button onClick={handleBack} sx={{ mr: 1 }}>
                            Back
                          </Button>
                          <Button onClick={handleNext} variant="contained">
                            Continue
                          </Button>
                        </Box>
                      </Grid>
                    </Grid>
                  </StepContent>
                </Step>

                {/* Step 4: Upload Documents */}
                <Step>
                  <StepLabel>
                    <Typography variant="h6">Upload Documents (Optional)</Typography>
                  </StepLabel>
                  <StepContent>
                    <Box
                      {...getRootProps()}
                      sx={{
                        border: '2px dashed',
                        borderColor: isDragActive ? 'primary.main' : 'grey.300',
                        borderRadius: 2,
                        p: 4,
                        textAlign: 'center',
                        cursor: 'pointer',
                        backgroundColor: isDragActive
                          ? 'action.hover'
                          : 'background.paper',
                        transition: 'all 0.3s',
                      }}
                    >
                      <input {...getInputProps()} />
                      <CloudUpload sx={{ fontSize: 48, color: 'primary.main', mb: 2 }} />
                      <Typography variant="h6" gutterBottom>
                        Upload P&L Statement
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Drag and drop a CSV or PDF file here, or click to browse
                      </Typography>
                    </Box>

                    {pnlFile && (
                      <Alert severity="success" sx={{ mt: 2 }}>
                        File uploaded: {pnlFile.name}
                      </Alert>
                    )}

                    <Box sx={{ mt: 3 }}>
                      <Button onClick={handleBack} sx={{ mr: 1 }}>
                        Back
                      </Button>
                      <Button
                        onClick={handleSubmit}
                        variant="contained"
                        disabled={loading}
                        startIcon={loading ? null : <Analytics />}
                      >
                        {loading ? 'Starting Analysis...' : 'Start Analysis'}
                      </Button>
                    </Box>
                  </StepContent>
                </Step>
              </Stepper>
            </CardContent>
          </Card>
        </motion.div>

        {/* Features Section */}
        <Grid container spacing={3} sx={{ mt: 4 }}>
          <Grid item xs={12} md={4}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent sx={{ textAlign: 'center', p: 3 }}>
                  <Assessment sx={{ fontSize: 48, color: 'primary.main', mb: 2 }} />
                  <Typography variant="h6" gutterBottom>
                    Comprehensive Analysis
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    AI-powered scraping of tax data, competitor rates, and market
                    analysis
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>
          <Grid item xs={12} md={4}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent sx={{ textAlign: 'center', p: 3 }}>
                  <TrendingUp sx={{ fontSize: 48, color: 'success.main', mb: 2 }} />
                  <Typography variant="h6" gutterBottom>
                    Financial Modeling
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Complete Excel model with IRR, cap rates, and cash flow
                    projections
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>
          <Grid item xs={12} md={4}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
            >
              <Card sx={{ height: '100%', borderRadius: 3 }}>
                <CardContent sx={{ textAlign: 'center', p: 3 }}>
                  <Analytics sx={{ fontSize: 48, color: 'secondary.main', mb: 2 }} />
                  <Typography variant="h6" gutterBottom>
                    Interactive Dashboard
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Real-time KPIs and visualizations for informed decision making
                  </Typography>
                </CardContent>
              </Card>
            </motion.div>
          </Grid>
        </Grid>
      </Container>
    </Box>
  );
};

export default HomePage;