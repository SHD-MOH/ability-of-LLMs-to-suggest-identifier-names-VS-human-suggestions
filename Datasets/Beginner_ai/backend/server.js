const db = require('./dataBase.js');
const express = require('express');
const cors = require('cors'); 
const path = require('path');
const bodyParser = require('body-parser'); 
const app = express();
const port = 3000;//was 5000
app.use(cors()); 



app.use(bodyParser.json());
app.use(bodyParser.urlencoded({ extended: true }));

app.use(express.static(path.join(__dirname, '../')));


app.listen(port, () => {
    console.log(`Server is running on http://localhost:${port}`);
    });

app.post('/submit-appoitment', (req, res) => {
    console.log('Received data:', req.body);
    const { ownername, petname, breed, age, gender, appointmentdate, appointmenttime, notes } = req.body;

    // backend Validation
    if (!ownername || !petname || !breed || !age || !gender || !appointmentdate || !appointmenttime) {
        return res.status(400).send('All fields are required');
    }

    const query =
    'INSERT INTO pet_appointments (ownername, petname, pettype, age, gender, appointmentdate, appointmenttime, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)';
    
    db.query(query, [ownername, petname, breed, age, gender, appointmentdate, appointmenttime, notes], (err, result) => {
        if (err) {
            console.error('Error inserting data into the db', err);
            return res.status(500).send('Internal server error');
        }
       
        const insertId = result.insertId;
    res.json({ 
        insertId, 
        ownername, 
        petname, 
        breed, 
        age, 
        gender, 
        appointmentdate, 
        appointmenttime, 
        notes 
});

});

});

app.post('/contact-us', (req, res) => {
    res.send('Data received successfully');
    console.log('Received data:', req.body);
    const { firstname,lastname,age, gender, address, age,city,breed,message } = req.body;

    // backend Validation
    if (!firstname|| !gender  || !message) {
        return res.status(400).send('All fields are required');
    }

    const query =
        'INSERT INTO users_info (firstname, lastname, age, gender,address,age,city,breed,message) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)';
    
    db.query(query, [firstname, lastname, age, gender,address,age,city,breed,message], (err, result) => {
        if (err) {
            console.error('Error inserting data into the db', err);
            return res.status(500).send('Internal server error');
        }
       
   return res.send('Data received successfully');
     
});
}
);