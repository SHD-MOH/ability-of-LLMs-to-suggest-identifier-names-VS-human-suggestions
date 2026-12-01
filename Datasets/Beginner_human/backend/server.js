const database = require('./dataBase.js');
const express = require('express');
const cors = require('cors'); 
const path = require('path');
const bodyParser = require('body-parser'); 
const app = express();
const PORT = 3000;//was 5000
app.use(cors()); 



app.use(bodyParser.json());
app.use(bodyParser.urlencoded({ extended: true }));

app.use(express.static(path.join(__dirname, '../')));


app.listen(PORT, () => {
    console.log(`Server is running on http://localhost:${PORT}`);
    });

app.post('/submit-appoitment', (req, res) => {
    console.log('Received data:', req.body);
    const { ownername, petname, petType, email, phone, date, time, massege } = req.body;

    // backend Validation
    if (!ownername || !petname || !petType || !email || !phone || !date || !time) {
        return res.status(400).send('All fields are required');
    }

    const sql =
    'INSERT INTO pet_appointments (ownername, petname, pettype, email, phone, appointmentdate, appointmenttime, massege) VALUES (?, ?, ?, ?, ?, ?, ?, ?)';
    
    database.query(sql, [ownername, petname, petType, email, phone, date, time, massege], (err, result) => {
        if (err) {
            console.error('Error inserting data into the database', err);
            return res.status(500).send('Internal server error');
        }
       
        const appointmentID = result.insertId;
    res.json({ 
        appointmentID, 
        ownername, 
        petname, 
        petType, 
        email, 
        phone, 
        date, 
        time, 
        massege 
});

});

});

app.post('/contact-us', (req, res) => {
    res.send('Data received successfully');
    console.log('Received data:', req.body);
    const { firstname,lastname,gender, mobile, dateOfBirth, email,language,petType,message } = req.body;

    // backend Validation
    if (!firstname|| !mobile  || !message) {
        return res.status(400).send('All fields are required');
    }

    const sql =
        'INSERT INTO users_info (firstname, lastname, gender, mobile,dateOfBirth,email,language,petType,message) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)';
    
    database.query(sql, [firstname, lastname, gender, mobile,dateOfBirth,email,language,petType,message], (err, result) => {
        if (err) {
            console.error('Error inserting data into the database', err);
            return res.status(500).send('Internal server error');
        }
       
   return res.send('Data received successfully');
     
});
}
);