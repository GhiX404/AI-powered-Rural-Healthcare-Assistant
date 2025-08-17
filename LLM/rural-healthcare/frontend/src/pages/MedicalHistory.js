import React from 'react';
import {
  Container,
  Paper,
  Typography,
  Box,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
} from '@mui/material';
import { useAuth } from '../hooks/useAuth';
import { useMedicalHistory } from '../hooks/useMedicalHistory';

const MedicalHistory = () => {
  const { user } = useAuth();
  const { medicalHistory, addMedicalRecord, deleteMedicalRecord } = useMedicalHistory();
  const [open, setOpen] = React.useState(false);
  const [newRecord, setNewRecord] = React.useState({
    condition: '',
    date: '',
    notes: '',
  });

  const handleAddRecord = async () => {
    await addMedicalRecord(newRecord);
    setOpen(false);
    setNewRecord({ condition: '', date: '', notes: '' });
  };

  const handleDeleteRecord = async (id) => {
    await deleteMedicalRecord(id);
  };

  return (
    <Container component="main" maxWidth="lg">
      <Paper elevation={3} sx={{ p: 4, mt: 8 }}>
        <Box sx={{ mb: 4 }}>
          <Typography variant="h5" component="h1" gutterBottom>
            Medical History
          </Typography>
          <Typography variant="subtitle1" color="textSecondary">
            Patient: {user?.name}
          </Typography>
        </Box>

        <Box sx={{ display: 'flex', justifyContent: 'flex-end', mb: 3 }}>
          <Button
            variant="contained"
            color="primary"
            onClick={() => setOpen(true)}
          >
            Add Medical Record
          </Button>
        </Box>

        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Date</TableCell>
                <TableCell>Condition</TableCell>
                <TableCell>Notes</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {medicalHistory.map((record) => (
                <TableRow key={record.id}>
                  <TableCell>{new Date(record.date).toLocaleDateString()}</TableCell>
                  <TableCell>{record.condition}</TableCell>
                  <TableCell>{record.notes}</TableCell>
                  <TableCell>
                    <Button
                      variant="outlined"
                      color="error"
                      size="small"
                      onClick={() => handleDeleteRecord(record.id)}
                    >
                      Delete
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Paper>

      <Dialog open={open} onClose={() => setOpen(false)}>
        <DialogTitle>Add Medical Record</DialogTitle>
        <DialogContent>
          <Box sx={{ mt: 2 }}>
            <TextField
              fullWidth
              label="Condition"
              name="condition"
              value={newRecord.condition}
              onChange={(e) => setNewRecord({ ...newRecord, condition: e.target.value })}
              margin="normal"
              required
            />
            <TextField
              fullWidth
              label="Date"
              type="date"
              name="date"
              value={newRecord.date}
              onChange={(e) => setNewRecord({ ...newRecord, date: e.target.value })}
              margin="normal"
              required
              InputLabelProps={{
                shrink: true,
              }}
            />
            <TextField
              fullWidth
              label="Notes"
              name="notes"
              value={newRecord.notes}
              onChange={(e) => setNewRecord({ ...newRecord, notes: e.target.value })}
              margin="normal"
              multiline
              rows={4}
            />
            <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 2 }}>
              <Button onClick={() => setOpen(false)}>Cancel</Button>
              <Button
                variant="contained"
                color="primary"
                onClick={handleAddRecord}
                sx={{ ml: 1 }}
              >
                Add Record
              </Button>
            </Box>
          </Box>
        </DialogContent>
      </Dialog>
    </Container>
  );
};

export default MedicalHistory;
