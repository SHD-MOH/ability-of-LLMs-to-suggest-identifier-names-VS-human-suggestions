const mysql = require('mysql2');
const connection = mysql.createConnection({
    host: 'localhost',
    user: 'root',
    password: 'root', 
    database: 'project'
});

connection.connect((err) => {
    if (err) {
        console.error('Failed to connect the database', err);
        return;
    }
    console.log('Connected to the database');
}
);

module.exports = connection;