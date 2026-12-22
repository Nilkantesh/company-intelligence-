def create_notification(db, user_id, company_id, title, body):
    db.execute("INSERT INTO notifications(user_id,company_id,title,body) VALUES(?,?,?,?)",
               (user_id, company_id, title, body))
    db.commit()
